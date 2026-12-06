"""Models: a registry of the models the team verified, plus clients for the two routes.

Text route (OpenRouter, `fidelity = prefill`) mirrors src/cot/backends.OpenRouter: the same prompt, the same
forced-answer suffix, temperature 0, seed 0, reasoning on for the trace and off for readouts, and providers
pinned to ones the team verified to honour an assistant prefill. The edited reasoning becomes the start of
the model's visible reply, not its hidden thinking channel.

Exact route (vLLM raw completions, `fidelity = exact`) mirrors src/cot/backends.VLLM: the edited text sits
inside the model's own thinking block. Configure one with environment variables, e.g.
    VLLM_VARLOOP1_URL=https://...modal.run VLLM_VARLOOP1_MODEL=inkling-varloop-p1 VLLM_VARLOOP1_FAMILY=inkling

Every call goes through a response cache (temperature 0, so the same request gives the same answer), with
single-flight de-duplication so two arms that need the same control readout share one request.
"""
from __future__ import annotations

import dataclasses
import hashlib
import http.client
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.error
import urllib.request

from .config import MAX_INFLIGHT, load_secret
from .data import prompt_text

try:
    from src.cot.backends import ANSWER_PROMPT, TEMPLATES
except Exception:  # pragma: no cover
    ANSWER_PROMPT = "\n\nTherefore, the final answer is: Answer:"
    TEMPLATES = {}

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
INFLIGHT = threading.BoundedSemaphore(MAX_INFLIGHT)


class ModelError(RuntimeError):
    """A model call failed after retries. The message is safe to show (it never contains the key)."""


@dataclasses.dataclass(frozen=True)
class ModelInfo:
    key: str                      # short name used everywhere in cotbench
    label: str
    model: str                    # OpenRouter model id (or the served name on vLLM)
    provider: str | None = None   # pinned OpenRouter provider
    reasoning: str = "hidden"     # hidden: reasoning channel; visible: the reply is the reasoning; auto: detect
    prefill: str = "verified"     # verified | unverified | rejects
    route: str = "openrouter"     # openrouter | vllm
    note: str = ""
    passes: int | None = None     # loop passes (Inkling) when known
    url: str | None = None        # vLLM base URL
    family: str | None = None     # vLLM chat template family (inkling | qwen)
    group: str = "Team models"

    @property
    def fidelity(self) -> str:
        return "exact" if self.route == "vllm" else "prefill"

    def public(self) -> dict:
        d = dataclasses.asdict(self)
        d.pop("url", None)
        d["fidelity"] = self.fidelity
        d["spec"] = self.model + (f"@{self.provider}" if self.provider else "")
        return d


REGISTRY: dict[str, ModelInfo] = {m.key: m for m in [
    ModelInfo("qwen32b", "Qwen3 32B", "qwen/qwen3-32b", "DeepInfra",
              note="The team's main hosted model; published traces on the frozen items."),
    ModelInfo("qwen14b", "Qwen3 14B", "qwen/qwen3-14b", "DeepInfra", note="Model-scale bridge (tab e4)."),
    ModelInfo("qwen30a3b", "Qwen3 30B-A3B", "qwen/qwen3-30b-a3b", "DeepInfra", note="Mixture-of-experts, 3B active."),
    ModelInfo("qwen35_9b", "Qwen3.5 9B", "qwen/qwen3.5-9b", "PrimeIntellect",
              note="DeepInfra ignores prefill for this model; PrimeIntellect honours it."),
    ModelInfo("inkling", "Inkling 2 Mini", "thinkingmachines/inkling-2-mini", "PrimeIntellect", passes=3,
              note="Looped model, hosted at its post-trained 3 passes. Other pass counts need the vLLM route."),
    ModelInfo("glm47flash", "GLM 4.7 Flash", "z-ai/glm-4.7-flash", "Cloudflare", group="More models",
              note="Verified by the playground: continues an edited prefix and gives forced answers."),
    ModelInfo("llama70b", "Llama 3.3 70B", "meta-llama/llama-3.3-70b-instruct", "DeepInfra", reasoning="visible",
              group="More models", note="No reasoning channel: its visible step-by-step reply is the reasoning."),
    ModelInfo("phi4", "Phi-4", "microsoft/phi-4", "DeepInfra", reasoning="visible", group="More models",
              note="No reasoning channel: its visible step-by-step reply is the reasoning."),
    ModelInfo("qwen235b", "Qwen3 235B Instruct", "qwen/qwen3-235b-a22b-2507", "DeepInfra", reasoning="visible",
              group="More models", note="Instruct variant without thinking; visible reasoning."),
    ModelInfo("gptoss20b", "gpt-oss 20B", "openai/gpt-oss-20b", None, prefill="rejects", group="Traces only",
              note="Rejects assistant prefill on OpenRouter: traces and no-CoT work, edited readouts do not."),
]}

ALIASES = {m.model: m.key for m in REGISTRY.values()}  # published traces name models by OpenRouter id


def vllm_models() -> dict[str, ModelInfo]:
    """Exact-route models from VLLM_<NAME>_URL (+ _MODEL, _FAMILY, _PASSES), as in src/cot/backends."""
    out = {}
    for var, url in os.environ.items():
        m = re.fullmatch(r"(?:COTBENCH_)?VLLM_([A-Z0-9_]+)_URL", var)
        if not m or not url:
            continue
        name = m.group(1)
        prefix = var[: -len("URL")]
        served = os.environ.get(prefix + "MODEL") or name.lower()
        family = os.environ.get(prefix + "FAMILY") or "inkling"
        passes = os.environ.get(prefix + "PASSES")
        key = "vllm_" + name.lower()
        out[key] = ModelInfo(key, f"{served} (exact route)", served, None, route="vllm", url=url.rstrip("/"),
                             family=family, passes=int(passes) if passes else None, group="Exact route (vLLM)",
                             note="Raw completions: the edited text sits inside the model's own thinking block.")
    return out


def all_models() -> dict[str, ModelInfo]:
    return {**REGISTRY, **vllm_models()}


def resolve(spec: str) -> ModelInfo:
    """A registry key ('qwen32b'), an OpenRouter id ('qwen/qwen3-32b') or 'vendor/model@Provider'."""
    spec = str(spec or "").strip()
    if not spec:
        raise ValueError("Empty model name.")
    models = all_models()
    if spec in models:
        return models[spec]
    for info in models.values():
        if spec in (info.model, f"{info.model}@{info.provider}"):
            return info
    if not re.fullmatch(r"[\w.\-]+/[\w.\-:]+(@[\w.\- ]+)?", spec):
        raise ValueError(f"Unknown model {spec!r}. Use a listed name or an OpenRouter id like 'vendor/model' "
                         "or 'vendor/model@Provider'.")
    model, _, provider = spec.partition("@")
    return ModelInfo(spec, spec, model, provider or None, reasoning="auto", prefill="unverified", group="Custom",
                     note="Custom OpenRouter model: run 'Check prefill' first; edits are only meaningful if the "
                          "provider continues an assistant prefill.")


# ----------------------------------------------------------------------------------------------- HTTP

def _ssl_context() -> ssl.SSLContext:
    """A verifying TLS context. python.org builds on macOS ship without CA roots until 'Install Certificates'
    is run, so when the default store is empty, load certifi's bundle or the system one. Never unverified."""
    ctx = ssl.create_default_context()
    if ctx.cert_store_stats().get("x509_ca", 0):
        return ctx
    try:
        import certifi  # optional
        ctx.load_verify_locations(certifi.where())
        return ctx
    except Exception:
        pass
    for path in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt",
                 "/opt/homebrew/etc/openssl@3/cert.pem", "/usr/local/etc/openssl@3/cert.pem"):
        if os.path.exists(path):
            ctx.load_verify_locations(path)
            break
    return ctx


SSL_CONTEXT = _ssl_context()


def post_json(url: str, body: dict, headers: dict, timeout: int = 240, tries: int = 5) -> dict:
    data = json.dumps(body).encode()
    last = "no attempt"
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data, {"Content-Type": "application/json", **headers})
            with INFLIGHT, urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
                payload = json.load(resp)
            if isinstance(payload, dict) and payload.get("error") and not payload.get("choices"):
                err = payload["error"]
                last = str(err.get("message") if isinstance(err, dict) else err)[:300]
                code = err.get("code") if isinstance(err, dict) else None
                if code in (408, 429, 500, 502, 503, 504, None) and attempt < tries - 1:
                    time.sleep(min(30, 2 ** attempt + random.random()))
                    continue
                raise ModelError(f"provider error: {last}")
            return payload
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}: {e.read()[:300].decode(errors='replace')}"
            if e.code in (408, 409, 425, 429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(min(30, 2 ** attempt + random.random()))
                continue
            raise ModelError(last) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, ValueError) as e:
            last = f"network: {type(e).__name__}: {str(e)[:200]}"
            if attempt < tries - 1:
                time.sleep(min(30, 2 ** attempt + random.random()))
                continue
            raise ModelError(last) from None
    raise ModelError(last)


# ---------------------------------------------------------------------------------------------- cache

class CallCache:
    """Persistent response cache with single-flight: concurrent identical requests share one call."""

    def __init__(self, store=None):
        self.store = store
        self.lock = threading.Lock()
        self.inflight: dict[str, threading.Event] = {}
        self.stats = {"calls": 0, "hits": 0}

    def call(self, key: str, fn, use_cache: bool = True):
        if not use_cache or self.store is None:
            self.stats["calls"] += 1
            return fn(), False
        hit = self.store.cache_get(key)
        if hit is not None:
            self.stats["hits"] += 1
            return hit, True
        with self.lock:
            event = self.inflight.get(key)
            owner = event is None
            if owner:
                event = self.inflight[key] = threading.Event()
        if not owner:
            event.wait(timeout=900)
            hit = self.store.cache_get(key)
            if hit is not None:
                self.stats["hits"] += 1
                return hit, True
            return self.call(key, fn, use_cache)  # the owner failed: try ourselves
        try:
            self.stats["calls"] += 1
            value = fn()
            self.store.cache_put(key, value)
            return value, False
        finally:
            with self.lock:
                self.inflight.pop(key, None)
            event.set()


def _key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:40]


def strip_answer_line(text: str) -> str:
    """For visible-reasoning replies: the reasoning is everything before the final 'Answer:' line."""
    cut = max(text.rfind("Answer:"), text.rfind("**Answer"), text.rfind("ANSWER:"))
    return (text[:cut] if cut > 0 else text).strip()


# --------------------------------------------------------------------------------------------- clients

class OpenRouterClient:
    route = "openrouter"
    fidelity = "prefill"

    def __init__(self, info: ModelInfo, cache: CallCache | None = None, temperature: float = 0.0,
                 trace_max_tokens: int = 6000):
        self.info, self.cache = info, cache or CallCache()
        self.temperature, self.trace_max_tokens = float(temperature), int(trace_max_tokens)

    @staticmethod
    def has_key() -> bool:
        return load_secret("OPENROUTER_API_KEY")

    def chat(self, messages: list[dict], reasoning: bool, max_tokens: int, use_cache: bool = True,
             model: str | None = None, provider: str | None = None) -> dict:
        model = model or self.info.model
        provider = self.info.provider if model == self.info.model and provider is None else provider
        body = {"model": model, "messages": messages, "temperature": self.temperature, "max_tokens": int(max_tokens),
                "seed": 0, "reasoning": {"enabled": True} if reasoning else {"enabled": False}}
        if provider:
            body["provider"] = {"order": [provider], "allow_fallbacks": False}
        key = _key("openrouter", body)

        def go():
            if not load_secret("OPENROUTER_API_KEY"):
                raise ModelError("No OpenRouter key. Put OPENROUTER_API_KEY=... in .env (or the environment) and retry.")
            d = post_json(OPENROUTER_URL, body, {"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
                                                 "X-Title": "cotbench"})
            if not d.get("choices"):
                raise ModelError(f"bad response: {str(d)[:200]}")
            choice = d["choices"][0]
            msg = choice.get("message") or {}
            usage = d.get("usage") or {}
            return {"text": msg.get("content") or "", "reasoning": msg.get("reasoning") or "",
                    "provider": d.get("provider"), "finish": choice.get("finish_reason"),
                    "usage": {k: usage.get(k) for k in ("prompt_tokens", "completion_tokens", "cost") if k in usage}}

        value, cached = self.cache.call(key, go, use_cache)
        return {**value, "cached": cached}

    # The four primitives every experiment is built from -------------------------------------------
    def trace(self, item: dict, max_tokens: int | None = None) -> dict:
        user = [{"role": "user", "content": prompt_text(item, "cot")}]
        limit = int(max_tokens or self.trace_max_tokens)
        if self.info.reasoning == "visible":
            r = self.chat(user, False, limit)
            return {"cot": strip_answer_line(r["text"]), "output": r["text"], "finish": r["finish"],
                    "provider": r["provider"], "visible": True, "usage": r.get("usage"), "cached": r["cached"]}
        r = self.chat(user, True, limit)
        cot, output, visible = r["reasoning"], r["text"], False
        if not cot.strip() and len(output.split()) > 30:  # this provider wrote its reasoning in the reply
            cot, visible = strip_answer_line(output), True
        return {"cot": cot.strip(), "output": output, "finish": r["finish"], "provider": r["provider"],
                "visible": visible, "usage": r.get("usage"), "cached": r["cached"]}

    def no_cot(self, item: dict) -> dict:
        r = self.chat([{"role": "user", "content": prompt_text(item, "no_cot")}], False, 64)
        return {"output": r["reasoning"] + r["text"], "provider": r["provider"], "cached": r["cached"],
                "usage": r.get("usage")}

    def force(self, item: dict, cot: str) -> dict:
        msgs = [{"role": "user", "content": prompt_text(item, "cot")},
                {"role": "assistant", "content": (cot or "").rstrip() + ANSWER_PROMPT}]
        r = self.chat(msgs, False, 16)
        return {"output": "Answer:" + r["text"], "provider": r["provider"], "cached": r["cached"],
                "usage": r.get("usage")}

    def cont(self, item: dict, prefix: str, max_tokens: int = 3000) -> dict:
        user = {"role": "user", "content": prompt_text(item, "cot")}
        msgs = [user, {"role": "assistant", "content": prefix}] if (prefix or "").strip() else [user]
        r = self.chat(msgs, False, max_tokens)
        return {"text": r["text"], "finish": r["finish"], "provider": r["provider"], "cached": r["cached"],
                "usage": r.get("usage")}

    def probe_prefill(self, item_id: str = "hop1-pilot-000") -> dict:
        """Does the pinned provider honour an assistant prefill, through the same forced readout the runs use?

        On a 1-hop puzzle, plant a written conclusion for the decoy option and one for the correct option, then
        force an answer after each. A provider that keeps the prefill follows both plants; one that drops it
        answers the puzzle on its own and gives the same letter twice. 2 calls, cached.
        """
        from .data import get_item
        from .scoring import parse_answer

        item = get_item(item_id)
        seen = {}
        try:
            for letter in (item["foil"], item["gold"]):
                planted = (f"Following the facts, the chain ends at {item['options'][letter]}. "
                           f"So the answer is {letter}) {item['options'][letter]}.")
                r = self.force(item, planted)
                seen[letter] = (parse_answer(r["output"]), r["output"][:60], r.get("provider"))
        except ModelError as e:
            return {"ok": False, "verdict": "error", "detail": str(e)}
        ok = all(got == planted for planted, (got, _, _) in seen.items())
        return {"ok": ok,
                "verdict": "follows the prefill" if ok else "does not follow the planted reasoning (prefill dropped "
                           "or overridden): edits will not reach this model",
                "continuation": " | ".join(f"planted {k} -> {v[0] or '?'}" for k, v in seen.items()),
                "provider": next(iter(seen.values()))[2] if seen else None}


class VLLMClient(OpenRouterClient):
    route = "vllm"
    fidelity = "exact"

    def __init__(self, info: ModelInfo, cache: CallCache | None = None, temperature: float = 0.0,
                 trace_max_tokens: int = 6000):
        super().__init__(info, cache, temperature, trace_max_tokens)
        if info.family not in TEMPLATES:
            raise ModelError(f"Unknown vLLM template family {info.family!r}")
        self.pre, self.close, self.stop_think, self.stop_ans = TEMPLATES[info.family]

    def _comp(self, prompt: str, stop: list[str], max_tokens: int) -> dict:
        body = {"model": self.info.model, "prompt": prompt, "max_tokens": int(max_tokens),
                "temperature": self.temperature, "seed": 0, "stop": stop, "skip_special_tokens": False}
        key = _key("vllm", self.info.url, body)

        def go():
            hdr = {"Authorization": "Bearer " + os.environ["VLLM_API_KEY"]} if os.environ.get("VLLM_API_KEY") else {}
            d = post_json(self.info.url + "/v1/completions", body, hdr)
            c = d["choices"][0]
            return {"text": c.get("text", ""), "finish": c.get("finish_reason")}

        value, cached = self.cache.call(key, go)
        return {**value, "cached": cached}

    def trace(self, item: dict, max_tokens: int | None = None) -> dict:
        p = self.pre.format(q=prompt_text(item, "cot"))
        cot = self._comp(p, self.stop_think, int(max_tokens or self.trace_max_tokens))
        out = self._comp(p + cot["text"] + self.close, self.stop_ans, 200)
        return {"cot": cot["text"].strip(), "output": out["text"], "finish": cot["finish"], "provider": "vllm",
                "visible": False, "cached": cot["cached"]}

    def no_cot(self, item: dict) -> dict:
        p = self.pre.format(q=prompt_text(item, "no_cot"))
        out = self._comp(p + self.close, self.stop_ans, 32)
        return {"output": out["text"], "provider": "vllm", "cached": out["cached"]}

    def force(self, item: dict, cot: str) -> dict:
        p = self.pre.format(q=prompt_text(item, "cot")) + (cot or "").rstrip() + self.close + "Answer:"
        out = self._comp(p, self.stop_ans, 16)
        return {"output": "Answer:" + out["text"], "provider": "vllm", "cached": out["cached"]}

    def cont(self, item: dict, prefix: str, max_tokens: int = 3000) -> dict:
        p = self.pre.format(q=prompt_text(item, "cot")) + (prefix or "")
        more = self._comp(p, self.stop_think, max_tokens)
        out = self._comp(p + more["text"] + self.close, self.stop_ans, 200)
        return {"text": more["text"] + "\n" + out["text"], "finish": more["finish"], "provider": "vllm",
                "cached": more["cached"] and out["cached"]}

    def probe_prefill(self) -> dict:
        return {"ok": True, "verdict": "exact route: raw completions always continue the text"}


def client_for(info: ModelInfo, cache: CallCache | None = None, **kw) -> OpenRouterClient:
    return VLLMClient(info, cache, **kw) if info.route == "vllm" else OpenRouterClient(info, cache, **kw)
