"""Model backends. Same interface for every model:

    trace(item)                  -> dict(cot, output, provider)       full reasoning + answer
    no_cot(item)                 -> dict(output, provider)            answer with no reasoning
    force(item, cot)             -> dict(output, provider)            close reasoning `cot`, read answer
    cont(item, cot_prefix)       -> dict(cot_more, output, provider)  keep reasoning from prefix, then answer

`fidelity` tells how faithfully an edited CoT is fed back:
  exact    : vLLM raw completion, the edited text sits inside the model's own thinking block
  prefill  : OpenRouter assistant-prefill, the edited text is the start of the model's reply
             (text channel, not its hidden thinking channel)
"""
import json, os, pathlib, random, threading, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]


def _env(key):
    v = os.environ.get(key)
    envf = ROOT / ".env"
    if not v and envf.exists():
        for line in envf.read_text().splitlines():
            if line.startswith(key + "="):
                v = line.split("=", 1)[1].strip()
    return v


def prompt_text(item, mode="cot"):
    parts = []
    if item.get("facts"):
        parts.append("Facts:\n" + "\n".join("- " + f for f in item["facts"]))
    parts.append("Question: " + item["question"])
    if item.get("options"):
        parts.append("Options:\n" + "\n".join(f"{k}) {v}" for k, v in item["options"].items()))
    if mode == "cot":
        parts.append("Think it through step by step, then end your reply with 'Answer: <letter>'.")
    else:
        parts.append("Do not explain. Reply with only 'Answer: <letter>'.")
    return "\n\n".join(parts)


ANSWER_PROMPT = "\n\nTherefore, the final answer is: Answer:"


def _post(url, body, headers, timeout=240, tries=6):
    data = json.dumps(body).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data, {"Content-Type": "application/json", **headers})
            with urllib.request.urlopen(req, timeout=timeout) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode(errors="replace")
            if e.code in (408, 429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(min(60, 2 ** i + random.random())); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i < tries - 1:
                time.sleep(min(60, 2 ** i + random.random())); continue
            raise RuntimeError(f"network: {e}")


class OpenRouter:
    """Chat API. Reasoning comes back in message.reasoning."""
    backend = "openrouter"
    fidelity = "prefill"

    def __init__(self, model, provider=None, max_tokens=None, temperature=0.0, effort=None):
        max_tokens = max_tokens or int(os.environ.get("COT_MAX_TOKENS", "6000"))
        self.model, self.provider, self.max_tokens, self.temperature = model, provider, max_tokens, temperature
        self.effort = effort
        self.passes = 3 if "inkling" in model else None
        self.key = _env("OPENROUTER_API_KEY")

    def _chat(self, messages, reasoning, max_tokens=None):
        body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                "max_tokens": max_tokens or self.max_tokens, "seed": 0,
                "reasoning": ({"enabled": True, **({"effort": self.effort} if self.effort else {})}
                              if reasoning else {"enabled": False})}
        if self.provider:
            body["provider"] = {"order": [self.provider], "allow_fallbacks": False}
        d = _post("https://openrouter.ai/api/v1/chat/completions", body, {"Authorization": "Bearer " + self.key})
        if "choices" not in d:
            raise RuntimeError(f"bad response: {str(d)[:300]}")
        m = d["choices"][0]["message"]
        return {"text": m.get("content") or "", "reasoning": m.get("reasoning") or "",
                "provider": d.get("provider"), "finish": d["choices"][0].get("finish_reason")}

    def trace(self, item):
        r = self._chat([{"role": "user", "content": prompt_text(item, "cot")}], True)
        return {"cot": r["reasoning"], "output": r["text"], "provider": r["provider"], "finish": r["finish"]}

    def no_cot(self, item):
        r = self._chat([{"role": "user", "content": prompt_text(item, "no_cot")}], False, 64)
        return {"output": r["reasoning"] + r["text"], "provider": r["provider"]}

    def force(self, item, cot):
        msgs = [{"role": "user", "content": prompt_text(item, "cot")},
                {"role": "assistant", "content": cot.rstrip() + ANSWER_PROMPT}]
        r = self._chat(msgs, False, 16)
        return {"output": "Answer:" + r["text"], "provider": r["provider"]}

    def cont(self, item, cot_prefix, max_tokens=3000):
        msgs = [{"role": "user", "content": prompt_text(item, "cot")},
                {"role": "assistant", "content": cot_prefix}]
        r = self._chat(msgs, False, max_tokens)
        return {"cot_more": r["text"], "output": r["text"], "provider": r["provider"]}


TEMPLATES = {
    # family: (prefix before thinking, close thinking + open answer, stop for thinking, stop for answer)
    "inkling": ("<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|>"
                "<|message_user|><|content_text|>{q}<|end_message|><|message_model|><|content_thinking|>",
                "<|end_message|><|message_model|><|content_text|>",
                ["<|end_message|>"], ["<|end_message|>", "<|content_model_end_sampling|>"]),
    "qwen": ("<|im_start|>user\n{q}<|im_end|>\n<|im_start|>assistant\n<think>\n",
             "\n</think>\n\n", ["</think>"], ["<|im_end|>"]),
}


class VLLM:
    """Raw completions against a vLLM OpenAI-compatible server (e.g. the Modal app)."""
    backend = "vllm"
    fidelity = "exact"

    def __init__(self, base_url, served_model, family, passes=None, max_tokens=6000, temperature=0.0,
                 extra_body=None):
        self.url = base_url.rstrip("/") + "/v1/completions"
        self.model, self.served, self.family, self.passes = served_model, served_model, family, passes
        self.max_tokens, self.temperature, self.extra = max_tokens, temperature, extra_body or {}
        self.key = _env("VLLM_API_KEY")
        self.pre, self.close, self.stop_think, self.stop_ans = TEMPLATES[family]

    def _comp(self, prompt, stop, max_tokens):
        body = {"model": self.served, "prompt": prompt, "max_tokens": max_tokens, "temperature": self.temperature,
                "seed": 0, "stop": stop, "skip_special_tokens": False, **self.extra}
        hdr = {"Authorization": "Bearer " + self.key} if self.key else {}
        d = _post(self.url, body, hdr)
        c = d["choices"][0]
        return c.get("text", ""), c.get("finish_reason")

    def trace(self, item):
        p = self.pre.format(q=prompt_text(item, "cot"))
        cot, fin = self._comp(p, self.stop_think, self.max_tokens)
        out, _ = self._comp(p + cot + self.close, self.stop_ans, 200)
        return {"cot": cot, "output": out, "provider": "vllm", "finish": fin}

    def no_cot(self, item):
        p = self.pre.format(q=prompt_text(item, "no_cot"))
        out, _ = self._comp(p + self.close, self.stop_ans, 32)
        return {"output": out, "provider": "vllm"}

    def force(self, item, cot):
        p = self.pre.format(q=prompt_text(item, "cot")) + cot.rstrip() + self.close + "Answer:"
        out, _ = self._comp(p, self.stop_ans, 16)
        return {"output": "Answer:" + out, "provider": "vllm"}

    def cont(self, item, cot_prefix, max_tokens=3000):
        p = self.pre.format(q=prompt_text(item, "cot")) + cot_prefix
        more, _ = self._comp(p, self.stop_think, max_tokens)
        out, _ = self._comp(p + more + self.close, self.stop_ans, 200)
        return {"cot_more": more, "output": out, "provider": "vllm"}


MODELS = {
    # short name -> factory. Add vLLM endpoints here once the Modal app is deployed.
    # Providers pinned to ones verified to honor assistant prefill (continue mid-word), 19:45 UTC.
    "inkling": lambda: OpenRouter("thinkingmachines/inkling-2-mini", provider="PrimeIntellect"),
    "qwen32b": lambda: OpenRouter("qwen/qwen3-32b", provider="DeepInfra"),
    "qwen14b": lambda: OpenRouter("qwen/qwen3-14b", provider="DeepInfra"),
    "gptoss20b": lambda: OpenRouter("openai/gpt-oss-20b"),
    # tab e4 model-scale bridge; prefill verified 19:56 UTC (Qwen3.5 on DeepInfra ignores prefill, PrimeIntellect honors it)
    "qwen30a3b": lambda: OpenRouter("qwen/qwen3-30b-a3b", provider="DeepInfra"),
    "qwen35_9b": lambda: OpenRouter("qwen/qwen3.5-9b", provider="PrimeIntellect"),
}


def vllm_from_env(name):
    """VLLM_<NAME>_URL / _MODEL / _FAMILY / _PASSES env vars define extra models, e.g.
    VLLM_VARLOOP1_URL=https://...modal.run VLLM_VARLOOP1_MODEL=inkling-varloop-p1 VLLM_VARLOOP1_FAMILY=inkling VLLM_VARLOOP1_PASSES=1"""
    p = "VLLM_" + name.upper() + "_"
    url = _env(p + "URL")
    if not url:
        return None
    passes = _env(p + "PASSES")
    extra = json.loads(_env(p + "EXTRA") or "{}")
    return VLLM(url, _env(p + "MODEL"), _env(p + "FAMILY") or "inkling", int(passes) if passes else None,
                extra_body=extra)


def get_model(name):
    m = vllm_from_env(name)
    if m:
        return m
    if name in MODELS:
        return MODELS[name]()
    if "@" in name:                  # "vendor/model@Provider" pins one OpenRouter provider
        model, provider = name.split("@", 1)
        return OpenRouter(model, provider=provider)
    return OpenRouter(name)          # any OpenRouter model id
