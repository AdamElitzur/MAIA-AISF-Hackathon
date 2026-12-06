"""Modal app: OpenAI-compatible vLLM servers for the CoT-robustness experiment.

Serves two open-weight reasoning models (see src/cot/MODAL.md for the runbook):

* ``inkling``        TML-d24-varloop-research (looped MoE) on ONE H100. One endpoint for all
                     loop pass counts N=1..5: the container runs one vLLM engine at a time and
                     restarts it with ``--hf-overrides`` when a request asks for another N.
                     Pick N with ``model="inkling-varloop-p{N}"`` (or ``?passes=N``).
* ``inkling_fixed``  Fallback: plain ``vllm serve`` for a single N fixed at deploy time
                     (``INKLING_FIXED_PASSES=5 modal deploy ...``). No proxy code involved.
* ``qwen3_8b``       Qwen/Qwen3-8B reference (non-looped) on one L40S / A100-40GB.

Deploy:      modal deploy src/cot/modal_serve.py      (script path, not ``-m``)
Pre-fetch:   modal run src/cot/modal_serve.py::download
Smoke test:  modal run src/cot/modal_serve.py::smoke --target inkling --passes 1,3,5

Module-level code only defines lazy Modal objects: importing this file needs no network.
Verified against the installed modal==1.7.0 client and vLLM main (2026-12-06), not deployed.
"""

from __future__ import annotations

import asyncio
import collections
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import modal

APP_NAME = "cot-vllm"
MINUTES = 60

# --------------------------------------------------------------------------- Inkling (looped)
INKLING_MODEL = "thinkingmachines/TML-d24-varloop-research"
INKLING_REVISION = "422ff4f8301c1e26ffbc3ec999a16f4bb450e78c"  # HF main on 2026-11-30
# H100 is "verified" in vLLM's Inkling-2 recipe. Fallbacks: "A100-80GB" (Ampere runs the
# NVFP4/MXFP8 experts with BF16 activations, so numerics differ: do not mix GPUs within one
# comparison) or "B200" (native NVFP4). Checkpoint is ~20 GB; needs >= 32 GB of GPU memory.
INKLING_GPU = "H100"
INKLING_PASSES_ALLOWED = (1, 2, 3, 4, 5)  # trained with 1-5 passes; 3 is the checkpoint default
INKLING_FIXED_PASSES = int(os.environ.get("INKLING_FIXED_PASSES", "3"))  # inkling_fixed only

# THE loop-count override, passed verbatim to `vllm serve --hf-overrides` with __N__ -> N.
# Checked in vLLM main (vllm/models/inkling2/configs.py): `text_config.loop_num_passes` is the
# serving option for varloop checkpoints, and nested overrides are merged key by key.
# If a vLLM build rejects it, use the alternative:
#     '{"text_config": {"loop_config": {"num_passes": __N__}}}'
HF_OVERRIDES_TEMPLATE = '{"text_config": {"loop_num_passes": __N__}}'

# All vLLM flags for Inkling in one place (model, revision, name, host, port, key added in code).
INKLING_VLLM_FLAGS = [
    "--max-model-len", "16384",
    "--trust-remote-code",
    "--gpu-memory-utilization", "0.90",
    "--reasoning-parser", "inkling",  # only affects /v1/chat/completions, not raw /v1/completions
    # Speculative decoding stays OFF: vLLM enables the bundled DSpark/MTP draft
    # (mtp.safetensors) only when --speculative-config is passed, so never add the recipe's
    # '--speculative-config {"method":"dspark",...}' here: it fails at pass counts other than 3.
    # "--enforce-eager",  # faster engine (re)start (no compile / CUDA graphs), slower decoding
]

# ------------------------------------------------------------------------- Qwen3-8B (reference)
QWEN_MODEL = "Qwen/Qwen3-8B"
QWEN_REVISION = "b968826d9c46dd6066d109eabc6255188de91218"
QWEN_SERVED_NAME = "qwen3-8b"
QWEN_GPU = ["L40S", "A100-40GB"]  # Modal falls back to the next type if the first is unavailable
QWEN_VLLM_FLAGS = ["--max-model-len", "16384", "--gpu-memory-utilization", "0.90"]

# ------------------------------------------------------------------------------- shared config
VLLM_PORT = 8000
SCALEDOWN_WINDOW = 10 * MINUTES  # GPU stays warm (and billed) this long after the last request
MAX_CONCURRENT_INPUTS = 64  # parallel requests per container; vLLM batches them
REQUEST_TIMEOUT = 30 * MINUTES  # per request, incl. waiting for an engine switch
VLLM_START_TIMEOUT = 25 * MINUTES  # first start may download ~20 GB and compile
DRAIN_TIMEOUT = 15 * MINUTES  # max wait for in-flight requests of the old N before a switch
FAIL_COOLDOWN = 2 * MINUTES  # after a failed start for N, fail fast instead of retrying
# Optional auth: Modal secret providing VLLM_API_KEY. Create it BEFORE deploying:
#   modal secret create vllm-api-key VLLM_API_KEY=<random string>
# Set to None to serve without a key (anyone with the URL can then spend our GPU budget).
API_KEY_SECRET_NAME: str | None = "vllm-api-key"

# Wheels need a host driver with CUDA 13 support (R580+). The devel image provides nvcc for any
# kernel JIT; 13.0 keeps the image's driver requirement at the CUDA 13 baseline.
CUDA_BASE_IMAGE = "nvidia/cuda:13.0.2-devel-ubuntu24.04"
HF_ENV = {
    "HF_HUB_ENABLE_HF_TRANSFER": "1",  # used by huggingface_hub < 1.0 (hf_transfer installed)
    "HF_XET_HIGH_PERFORMANCE": "1",  # its replacement in huggingface_hub >= 1.0 (vLLM needs >= 2)
}
DOWNLOAD_KERNELS = (
    "vllm download-kernels || echo 'WARN: vllm download-kernels failed; FlashInfer may JIT at startup'"
)

# vLLM nightly (Inkling 2 is in vLLM main, not yet in a release; recipe: min_vllm_version 0.35.0).
# Installed with uv, as vLLM's docs require for nightly indices (they call plain pip "not
# supported" there because pip mixes versions across indices). The nightly default variant is
# CUDA 13.2, so torch must come from PyTorch's cu132 index. The image is built once at deploy
# and cached, so every container runs the same nightly until you rebuild (MODAL_FORCE_BUILD=1).
inkling_image = (
    modal.Image.from_registry(CUDA_BASE_IMAGE, add_python="3.12")
    .entrypoint([])
    .uv_pip_install(
        "vllm",
        "hf_transfer",
        extra_index_url="https://wheels.vllm.ai/nightly",
        extra_options="--torch-backend=cu132",
    )
    .run_commands(DOWNLOAD_KERNELS)
    .env(HF_ENV)
)
# Alternative 1, the pip command from the organisers' notes (may resolve badly, see above):
#   .run_commands("pip install -U vllm hf_transfer --pre --extra-index-url https://wheels.vllm.ai/nightly")
# Alternative 2, vLLM's official nightly container (CUDA/torch/FlashInfer already matched):
#   modal.Image.from_registry("vllm/vllm-openai:nightly",
#       setup_dockerfile_commands=["RUN ln -sf /usr/bin/python3 /usr/local/bin/python"]
#   ).entrypoint([]).uv_pip_install("hf_transfer").env(HF_ENV)
# Alternative 3, pinned stable once a release supports Inkling2LoopForConditionalGeneration:
#   .uv_pip_install("vllm==0.35.0", "hf_transfer")   # 0.34.0 does NOT support it

# Qwen reference: standard stable vLLM (its cu130 wheels match the default PyPI torch).
qwen_image = (
    modal.Image.from_registry(CUDA_BASE_IMAGE, add_python="3.12")
    .entrypoint([])
    .uv_pip_install("vllm==0.34.0", "hf_transfer")
    .run_commands(DOWNLOAD_KERNELS)
    .env(HF_ENV)
)

download_image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("huggingface_hub>=1.0", "hf_transfer")
    .env(HF_ENV)
)

hf_cache_vol = modal.Volume.from_name("hf-cache", create_if_missing=True)
vllm_cache_vol = modal.Volume.from_name("vllm-cache", create_if_missing=True)
VOLUMES = {"/root/.cache/huggingface": hf_cache_vol, "/root/.cache/vllm": vllm_cache_vol}
SECRETS = [modal.Secret.from_name(API_KEY_SECRET_NAME)] if API_KEY_SECRET_NAME else []

app = modal.App(APP_NAME)

json.loads(HF_OVERRIDES_TEMPLATE.replace("__N__", "1"))  # fail fast if the template is edited badly


# ================================================================== vLLM command + process
def inkling_served_name(n: int) -> str:
    return f"inkling-varloop-p{n}"


def inkling_hf_overrides(n: int) -> str:
    return HF_OVERRIDES_TEMPLATE.replace("__N__", str(int(n)))


def _vllm_cmd(model: str, revision: str, served_name: str, flags: list[str], host: str,
              extra: list[str] | None = None) -> list[str]:
    cmd = ["vllm", "serve", model, "--revision", revision, "--served-model-name", served_name,
           "--host", host, "--port", str(VLLM_PORT), *flags, *(extra or [])]
    key = os.environ.get("VLLM_API_KEY")
    if key:
        cmd += ["--api-key", key]
    return cmd


def inkling_cmd(n: int, host: str = "127.0.0.1") -> list[str]:
    return _vllm_cmd(INKLING_MODEL, INKLING_REVISION, inkling_served_name(n), INKLING_VLLM_FLAGS,
                     host, ["--hf-overrides", inkling_hf_overrides(n)])


def _redact(cmd: list[str]) -> str:
    out = list(cmd)
    if "--api-key" in out:
        out[out.index("--api-key") + 1] = "***"
    return " ".join(out)


def _pkg_version(name: str) -> str:
    try:
        from importlib.metadata import version
        return version(name)
    except Exception:
        return "unknown"


class VllmProcess:
    """One `vllm serve` subprocess: start, wait for /health, stop (whole process group)."""

    def __init__(self) -> None:
        self.proc: subprocess.Popen | None = None
        self.tail: collections.deque[str] = collections.deque(maxlen=80)

    def start(self, cmd: list[str], tag: str) -> None:
        self.tail.clear()
        print(f"[serve] starting {tag}: {_redact(cmd)}", flush=True)
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, errors="replace", bufsize=1,
                                     start_new_session=True)
        threading.Thread(target=self._pump, args=(self.proc, tag), daemon=True).start()

    def _pump(self, proc: subprocess.Popen, tag: str) -> None:
        for line in proc.stdout:  # mirrors vLLM logs into Modal logs, keeps a tail for errors
            self.tail.append(line.rstrip())
            sys.stdout.write(f"[vllm {tag}] {line}")
            sys.stdout.flush()

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def log_tail(self, n: int = 40) -> str:
        return "\n".join(list(self.tail)[-n:])

    def wait_healthy(self, port: int, timeout: float) -> None:
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc is None or self.proc.poll() is not None:
                code = None if self.proc is None else self.proc.returncode
                self.stop()  # reap engine-core children that may still hold GPU memory
                raise RuntimeError(f"vLLM exited (code {code}) before becoming healthy. "
                                   f"Last log lines:\n{self.log_tail()}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as r:
                    if r.status == 200:
                        return
            except Exception:
                pass
            time.sleep(2)
        self.stop()
        raise TimeoutError(f"vLLM not healthy after {timeout:.0f}s. Last log lines:\n{self.log_tail()}")

    def stop(self, grace: float = 30) -> None:
        proc, self.proc = self.proc, None
        if proc is None:
            return
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=grace)
            except subprocess.TimeoutExpired:
                pass
        try:  # also reap engine-core children left in the group
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        try:
            proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            pass


def _wait_gpu_memory_free(max_used_mib: int = 3000, timeout: float = 90) -> None:
    """After stopping an engine, wait until the GPU memory is actually released."""
    if not shutil.which("nvidia-smi"):
        return
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used",
                                  "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=10).stdout
            if max(int(x) for x in out.split()) <= max_used_mib:
                return
        except Exception:
            return
        time.sleep(2)
    print("[serve] WARN: GPU memory still in use after engine stop; starting anyway", flush=True)


def _commit_volumes() -> None:
    for vol in (hf_cache_vol, vllm_cache_vol):
        try:
            vol.commit()
        except Exception as exc:  # not fatal: Modal also commits when the container exits
            print(f"[serve] volume commit skipped: {exc}", flush=True)


def _commit_when_healthy(engine: "VllmProcess") -> None:
    """Background thread for plain web_server functions: persist caches once vLLM is up."""
    def run() -> None:
        try:
            engine.wait_healthy(VLLM_PORT, VLLM_START_TIMEOUT)
            _commit_volumes()
        except Exception as exc:  # noqa: BLE001 - logging only; Modal reports the failure
            print(f"[serve] engine did not become healthy: {exc}", flush=True)
    threading.Thread(target=run, daemon=True).start()


# ============================================================ engine switching (one GPU)
class EngineError(RuntimeError):
    pass


class EngineSwitcher:
    """Runs one engine (one pass count) at a time and switches between pass counts safely.

    A request for the running N is admitted at once. A request for another N marks it
    `wanted`: new requests for the old N then queue, in-flight ones drain (at most
    DRAIN_TIMEOUT), and a background task restarts the engine. Every request queued for the
    new N then runs on it. So mixing N in one burst works, but each switch costs an engine
    restart: send requests grouped by N.
    """

    def __init__(self, start, alive, drain_timeout: float = DRAIN_TIMEOUT,
                 fail_cooldown: float = FAIL_COOLDOWN, poll: float = 5.0) -> None:
        self._start, self._alive = start, alive  # start(n) blocks until healthy or raises
        self.drain_timeout, self.fail_cooldown, self.poll = drain_timeout, fail_cooldown, poll
        self.cond = asyncio.Condition()
        self.current: int | None = None  # pass count of the healthy running engine
        self.wanted: int | None = None  # pass count waiting to take over
        self.wanted_deadline = 0.0
        self.loading: int | None = None  # pass count being started
        self.inflight = 0
        self.gen = 0  # bumps at every switch, so stale releases are ignored
        self.waiting: collections.Counter[int] = collections.Counter()
        self.failed: dict[int, tuple[float, str]] = {}
        self.history: list[dict] = []
        self.last_error: str | None = None
        self._task = None

    def status(self) -> dict:
        return {"current_passes": self.current, "loading_passes": self.loading,
                "wanted_passes": self.wanted, "inflight": self.inflight,
                "queued": {str(k): v for k, v in self.waiting.items() if v},
                "failed": {str(k): {"age_s": round(time.time() - t), "error": e[-2000:]}
                           for k, (t, e) in self.failed.items()},
                "switches": self.history[-20:], "last_error": self.last_error}

    async def acquire(self, n: int) -> int:
        loop = asyncio.get_running_loop()
        async with self.cond:
            self.waiting[n] += 1
            try:
                while True:
                    if self.current is not None and self.loading is None and not self._alive():
                        self.last_error = f"engine p{self.current} exited unexpectedly"
                        print(f"[serve] {self.last_error}", flush=True)
                        self.current = None
                    if self.current == n and self.loading is None and self.wanted in (None, n):
                        self.inflight += 1
                        return self.gen
                    if self.loading is None:
                        fail = self.failed.get(n)
                        if fail and time.time() - fail[0] < self.fail_cooldown:
                            raise EngineError(f"engine for passes={n} failed to start "
                                              f"{time.time() - fail[0]:.0f}s ago: {fail[1]}")
                        # Claim the next switch, but only once everyone already queued for
                        # the running N was admitted (else a fresh engine is torn down unused).
                        if (self.wanted is None and self.current != n
                                and not (self.current is not None and self.waiting[self.current])):
                            self.wanted = n
                            self.wanted_deadline = loop.time() + self.drain_timeout
                        if self.wanted == n and (self.inflight == 0
                                                 or loop.time() >= self.wanted_deadline):
                            if self.inflight:
                                print(f"[serve] WARN: switching with {self.inflight} requests "
                                      "still in flight (drain timeout)", flush=True)
                            self.loading, self.current, self.inflight = n, None, 0
                            self.gen += 1
                            self._task = asyncio.ensure_future(self._switch(n))
                    try:
                        await asyncio.wait_for(self.cond.wait(), timeout=self.poll)
                    except asyncio.TimeoutError:
                        pass
            finally:
                self.waiting[n] -= 1
                if self.wanted == n and self.loading is None and self.waiting[n] <= 0:
                    self.wanted = None  # every requester for n gave up (e.g. client disconnect)
                    self.cond.notify_all()

    async def release(self, gen: int) -> None:
        async with self.cond:
            if gen == self.gen and self.inflight > 0:
                self.inflight -= 1
            self.cond.notify_all()

    async def _switch(self, n: int) -> None:
        t0 = time.time()
        err = None
        try:
            await asyncio.to_thread(self._start, n)
        except Exception as exc:  # noqa: BLE001 - report any start failure to the requesters
            err = f"{type(exc).__name__}: {exc}"
        took = round(time.time() - t0, 1)
        async with self.cond:
            self.loading, self.wanted = None, None
            if err is None:
                self.current = n
                self.failed.pop(n, None)
            else:
                self.failed[n] = (time.time(), err)
                self.last_error = err
            self.history.append({"passes": n, "ok": err is None, "seconds": took,
                                 "at": time.strftime("%H:%M:%S")})
            self.cond.notify_all()
        print(f"[serve] engine passes={n} {'ready' if err is None else 'FAILED'} after {took}s",
              flush=True)


_MODEL_RE = re.compile(r"^inkling-varloop-p(\d+)$")
_HOP_HEADERS = {"host", "content-length", "connection", "keep-alive", "proxy-authenticate",
                "proxy-authorization", "te", "trailer", "trailers", "transfer-encoding",
                "upgrade", "accept-encoding"}


def resolve_passes(query: dict, headers: dict, body: bytes, current: int | None):
    """Return (passes, body, error). Pass count from ?passes=, X-Loop-Passes, or the model name."""
    payload = None
    if body:
        try:
            payload = json.loads(body)
        except ValueError:
            payload = None
    raw = query.get("passes") or headers.get("x-loop-passes")
    model = payload.get("model") if isinstance(payload, dict) else None
    n = None
    if raw:
        try:
            n = int(raw)
        except ValueError:
            return None, body, f"passes must be an integer, got {raw!r}"
    elif isinstance(model, str) and _MODEL_RE.match(model):
        n = int(_MODEL_RE.match(model).group(1))
    elif model is None and current is not None:
        n = current  # e.g. /tokenize without a model: use whatever is loaded
    if n is None:
        names = ", ".join(inkling_served_name(k) for k in INKLING_PASSES_ALLOWED)
        return None, body, f"set model to one of [{names}] or add ?passes=N (got model={model!r})"
    if n not in INKLING_PASSES_ALLOWED:
        return None, body, f"passes={n} not allowed; allowed: {list(INKLING_PASSES_ALLOWED)}"
    if isinstance(payload, dict) and "model" in payload and payload["model"] != inkling_served_name(n):
        payload["model"] = inkling_served_name(n)
        body = json.dumps(payload).encode()
    return n, body, None


def build_switching_app(start_engine, engine_alive, upstream_port: int = VLLM_PORT,
                        api_key: str | None = None, info: dict | None = None):
    """ASGI app (Starlette + aiohttp, both vLLM dependencies) proxying to the current engine."""
    import hmac

    import aiohttp
    from starlette.applications import Starlette
    from starlette.background import BackgroundTask
    from starlette.responses import JSONResponse, Response, StreamingResponse
    from starlette.routing import Route

    switcher = EngineSwitcher(start_engine, engine_alive)
    session_box: dict = {}
    background: set = set()

    def err(status: int, msg: str, kind: str = "invalid_request_error") -> JSONResponse:
        return JSONResponse({"error": {"message": msg, "type": kind, "code": status}}, status)

    def authorized(request) -> bool:
        if not api_key:
            return True
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        return scheme.lower() == "bearer" and hmac.compare_digest(token.encode(), api_key.encode())

    def session() -> aiohttp.ClientSession:
        if "s" not in session_box:
            session_box["s"] = aiohttp.ClientSession(
                connector=aiohttp.TCPConnector(limit=256), auto_decompress=False,
                timeout=aiohttp.ClientTimeout(total=None, sock_connect=30))
        return session_box["s"]

    def status_body() -> dict:
        return {**(info or {}), **switcher.status(),
                "allowed_passes": list(INKLING_PASSES_ALLOWED),
                "hf_overrides_template": HF_OVERRIDES_TEMPLATE}

    async def health(request):
        return JSONResponse({"ok": True, "current_passes": switcher.current,
                             "loading_passes": switcher.loading})

    async def status(request):
        if not authorized(request):
            return err(401, "Unauthorized", "auth_error")
        return JSONResponse(status_body())

    async def load(request):
        """POST /admin/load?passes=N[&wait=0]: (re)start the engine for N ahead of a batch."""
        if not authorized(request):
            return err(401, "Unauthorized", "auth_error")
        try:
            n = int(request.query_params.get("passes", ""))
        except ValueError:
            return err(400, "usage: POST /admin/load?passes=N[&wait=0]")
        if n not in INKLING_PASSES_ALLOWED:
            return err(400, f"passes must be one of {list(INKLING_PASSES_ALLOWED)}")

        async def warm():
            gen = await switcher.acquire(n)
            await switcher.release(gen)

        async def warm_quietly():
            try:
                await warm()
            except Exception as exc:  # noqa: BLE001 - visible via /admin/status "failed"
                print(f"[serve] background load passes={n} failed: {exc}", flush=True)

        if request.query_params.get("wait", "1") in ("0", "false", "no"):
            task = asyncio.ensure_future(warm_quietly())
            background.add(task)
            task.add_done_callback(background.discard)
            return JSONResponse({**status_body(), "accepted_passes": n}, 202)
        try:
            await warm()
        except EngineError as exc:
            return err(503, str(exc), "engine_unavailable")
        return JSONResponse(status_body())

    async def models(request):
        if not authorized(request):
            return err(401, "Unauthorized", "auth_error")
        data = [{"id": inkling_served_name(k), "object": "model", "owned_by": "vllm",
                 "root": INKLING_MODEL, "loop_passes": k, "loaded": k == switcher.current}
                for k in INKLING_PASSES_ALLOWED]
        return JSONResponse({"object": "list", "data": data})

    async def proxy(request):
        if not authorized(request):
            return err(401, "Unauthorized", "auth_error")
        body = await request.body()
        n, body, problem = resolve_passes(dict(request.query_params),
                                          {k.lower(): v for k, v in request.headers.items()},
                                          body, switcher.current)
        if problem:
            return err(400, problem)
        try:
            gen = await switcher.acquire(n)
        except EngineError as exc:
            return err(503, str(exc), "engine_unavailable")
        done = {"released": False}

        async def release_once():
            if not done["released"]:
                done["released"] = True
                await switcher.release(gen)

        params = [(k, v) for k, v in request.query_params.multi_items() if k != "passes"]
        headers = {k: v for k, v in request.headers.items()
                   if k.lower() not in _HOP_HEADERS and k.lower() != "x-loop-passes"}
        url = f"http://127.0.0.1:{upstream_port}{request.url.path}"
        try:
            resp = await session().request(request.method, url, params=params, headers=headers,
                                            data=body or None)
        except Exception as exc:  # noqa: BLE001
            await release_once()
            return err(502, f"upstream vLLM error: {type(exc).__name__}: {exc}", "upstream_error")
        out_headers = {k: v for k, v in resp.headers.items() if k.lower() not in _HOP_HEADERS}
        out_headers["x-loop-passes"] = str(n)
        if "text/event-stream" not in resp.headers.get("content-type", ""):
            try:
                content = await resp.read()
            finally:
                resp.release()
                await release_once()
            return Response(content, status_code=resp.status, headers=out_headers)

        async def stream():
            try:
                async for chunk in resp.content.iter_any():
                    yield chunk
            finally:
                resp.release()
                await release_once()

        return StreamingResponse(stream(), status_code=resp.status, headers=out_headers,
                                 background=BackgroundTask(release_once))

    routes = [
        Route("/health", health, methods=["GET"]),
        Route("/admin/status", status, methods=["GET"]),
        Route("/admin/load", load, methods=["POST"]),
        Route("/v1/models", models, methods=["GET"]),
        Route("/{path:path}", proxy, methods=["GET", "POST", "PUT", "PATCH", "DELETE"]),
    ]
    asgi = Starlette(routes=routes)
    asgi.state.switcher = switcher
    return asgi


# ======================================================================= Modal functions
@app.function(image=inkling_image, gpu=INKLING_GPU, volumes=VOLUMES, secrets=SECRETS,
              timeout=REQUEST_TIMEOUT, scaledown_window=SCALEDOWN_WINDOW, max_containers=1)
@modal.concurrent(max_inputs=MAX_CONCURRENT_INPUTS)
@modal.asgi_app()
def inkling():
    """All pass counts on one GPU; the engine is (re)started lazily for the requested N."""
    engine = VllmProcess()

    def start(n: int) -> None:
        engine.stop()
        _wait_gpu_memory_free()
        engine.start(inkling_cmd(n), tag=f"p{n}")
        engine.wait_healthy(VLLM_PORT, VLLM_START_TIMEOUT)
        _commit_volumes()  # persist downloaded weights / compile cache for the next container

    info = {"model": INKLING_MODEL, "revision": INKLING_REVISION, "gpu": INKLING_GPU,
            "vllm_version": _pkg_version("vllm"), "torch_version": _pkg_version("torch"),
            "vllm_flags": INKLING_VLLM_FLAGS}
    print(f"[serve] inkling switching proxy up: {json.dumps(info)}", flush=True)
    return build_switching_app(start, engine.alive, api_key=os.environ.get("VLLM_API_KEY"),
                               info=info)


@app.function(image=inkling_image, gpu=INKLING_GPU, volumes=VOLUMES, secrets=SECRETS,
              timeout=REQUEST_TIMEOUT, scaledown_window=SCALEDOWN_WINDOW, max_containers=1,
              env={"INKLING_FIXED_PASSES": str(INKLING_FIXED_PASSES)})
@modal.concurrent(max_inputs=MAX_CONCURRENT_INPUTS)
@modal.web_server(port=VLLM_PORT, startup_timeout=VLLM_START_TIMEOUT)
def inkling_fixed():
    """Fallback without the proxy: plain vLLM for one N chosen at deploy time."""
    n = INKLING_FIXED_PASSES
    print(f"[serve] inkling_fixed passes={n} vllm={_pkg_version('vllm')}", flush=True)
    engine = VllmProcess()
    engine.start(inkling_cmd(n, host="0.0.0.0"), tag=f"p{n}")
    _commit_when_healthy(engine)


@app.function(image=qwen_image, gpu=QWEN_GPU, volumes=VOLUMES, secrets=SECRETS,
              timeout=REQUEST_TIMEOUT, scaledown_window=SCALEDOWN_WINDOW, max_containers=1)
@modal.concurrent(max_inputs=MAX_CONCURRENT_INPUTS)
@modal.web_server(port=VLLM_PORT, startup_timeout=VLLM_START_TIMEOUT)
def qwen3_8b():
    print(f"[serve] qwen3_8b vllm={_pkg_version('vllm')}", flush=True)
    engine = VllmProcess()
    engine.start(_vllm_cmd(QWEN_MODEL, QWEN_REVISION, QWEN_SERVED_NAME, QWEN_VLLM_FLAGS,
                           host="0.0.0.0"), tag="qwen")
    _commit_when_healthy(engine)


@app.function(image=download_image, volumes={"/root/.cache/huggingface": hf_cache_vol},
              timeout=60 * MINUTES)
def download(which: str = "all"):
    """CPU-only pre-download of the weights into the hf-cache volume (no GPU billed)."""
    from huggingface_hub import snapshot_download

    targets = {"inkling": (INKLING_MODEL, INKLING_REVISION), "qwen": (QWEN_MODEL, QWEN_REVISION)}
    for name, (repo, rev) in targets.items():
        if which in ("all", name):
            t0 = time.time()
            path = snapshot_download(repo, revision=rev)
            print(f"{repo}@{rev[:10]} -> {path} in {time.time() - t0:.0f}s", flush=True)
    hf_cache_vol.commit()


# ============================================================================ smoke test
INKLING_SMOKE_PROMPT = (
    "<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|>"
    "<|message_user|><|content_text|>What is 17 + 25? Reply with just the number.<|end_message|>"
)
QWEN_SMOKE_PROMPT = ("<|im_start|>user\nWhat is 17 + 25? Reply with just the number.<|im_end|>\n"
                     "<|im_start|>assistant\n")


def _http(url: str, payload: dict | None = None, api_key: str = "", timeout: float = 900,
          method: str | None = None):
    """Stdlib HTTP call -> (status, parsed JSON or text, seconds). Follows Modal's 303s."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"))
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read()
    try:
        body = json.loads(raw)
    except ValueError:
        body = raw.decode(errors="replace")[:2000]
    return status, body, time.time() - t0


def smoke_endpoint(base_url: str, model: str, prompt: str, api_key: str = "",
                   max_tokens: int = 512) -> bool:
    """GET /v1/models and one raw /v1/completions call; prints latency and a text preview."""
    base_url = base_url.rstrip("/")
    st, body, dt = _http(f"{base_url}/v1/models", api_key=api_key)
    ids = [m.get("id") for m in body.get("data", [])] if isinstance(body, dict) else body
    print(f"  GET /v1/models -> {st} in {dt:.1f}s: {ids}")
    payload = {"model": model, "prompt": prompt, "max_tokens": max_tokens, "temperature": 0,
               "seed": 0, "skip_special_tokens": False}
    st, body, dt = _http(f"{base_url}/v1/completions", payload, api_key=api_key)
    if st != 200 or not isinstance(body, dict) or not body.get("choices"):
        print(f"  POST /v1/completions [{model}] -> {st} in {dt:.1f}s: FAILED\n  {body}")
        return False
    toks = (body.get("usage") or {}).get("completion_tokens", 0)
    text = body["choices"][0].get("text", "")
    print(f"  POST /v1/completions [{model}] -> {st} in {dt:.1f}s, {toks} tokens "
          f"({toks / max(dt, 1e-6):.1f} tok/s incl. overhead)")
    print(f"  text[:300]: {text[:300]!r}")
    return True


@app.local_entrypoint()
def smoke(target: str = "inkling", passes: str = "3", inkling_url: str = "",
          qwen_url: str = "", api_key: str = ""):
    """Hit the DEPLOYED endpoints. target: inkling | qwen | fixed | all (all = 2 GPUs warm)."""
    api_key = api_key or os.environ.get("VLLM_API_KEY", "")
    if API_KEY_SECRET_NAME and not api_key:
        print("WARN: no API key given (--api-key or env VLLM_API_KEY); expect 401s")

    def url_of(fn_name: str) -> str:
        return modal.Function.from_name(APP_NAME, fn_name).get_web_url()

    ok = True
    if target in ("inkling", "all"):
        base = (inkling_url or url_of("inkling")).rstrip("/")
        print(f"[inkling] {base}")
        st, body, dt = _http(f"{base}/admin/status", api_key=api_key)
        print(f"  GET /admin/status -> {st} in {dt:.1f}s (includes container cold start)")
        for n in [int(x) for x in passes.split(",") if x.strip()]:
            t0 = time.time()
            st, body, _ = _http(f"{base}/admin/load?passes={n}&wait=0", {}, api_key=api_key)
            while st in (200, 202) and isinstance(body, dict) and body.get("current_passes") != n:
                fail = (body.get("failed") or {}).get(str(n))
                if (fail and fail["age_s"] <= time.time() - t0 and body.get("loading_passes") != n) \
                        or time.time() - t0 > VLLM_START_TIMEOUT + 5 * MINUTES:
                    break
                time.sleep(10)
                st, body, _ = _http(f"{base}/admin/status", api_key=api_key)
            loaded = isinstance(body, dict) and body.get("current_passes") == n
            print(f"  passes={n}: engine {'ready' if loaded else 'NOT ready'} after "
                  f"{time.time() - t0:.0f}s (switch latency)")
            if not loaded:
                print(f"  status: {json.dumps(body)[:3000]}")
                ok = False
                continue
            ok &= smoke_endpoint(base, inkling_served_name(n), INKLING_SMOKE_PROMPT, api_key)
    if target in ("fixed",):
        base = (inkling_url or url_of("inkling_fixed")).rstrip("/")
        print(f"[inkling_fixed passes={INKLING_FIXED_PASSES}] {base}")
        ok &= smoke_endpoint(base, inkling_served_name(INKLING_FIXED_PASSES),
                             INKLING_SMOKE_PROMPT, api_key)
    if target in ("qwen", "all"):
        base = (qwen_url or url_of("qwen3_8b")).rstrip("/")
        print(f"[qwen3-8b] {base} (first call includes cold start)")
        ok &= smoke_endpoint(base, QWEN_SERVED_NAME, QWEN_SMOKE_PROMPT, api_key)
    print("SMOKE OK" if ok else "SMOKE FAILED")
    if not ok:
        raise SystemExit(1)
