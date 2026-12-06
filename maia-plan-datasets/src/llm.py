"""Shared LLM client: OpenRouter's OpenAI-compatible API (OpenAI, Anthropic, etc. models).

    from src.llm import chat
    chat("Say hi", model="openai/gpt-4o-mini")

Reads OPENROUTER_API_KEY from the environment or a gitignored .env. Stdlib only.
With the OpenAI SDK instead: OpenAI(base_url=BASE_URL, api_key=os.environ["OPENROUTER_API_KEY"]).
"""
import json, os, pathlib, urllib.request

BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-4o-mini"


def _key():
    k = os.environ.get("OPENROUTER_API_KEY")
    env = pathlib.Path(__file__).resolve().parents[1] / ".env"
    if not k and env.exists():
        for line in env.read_text().splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                k = line.split("=", 1)[1].strip()
    if not k:
        raise RuntimeError("Set OPENROUTER_API_KEY (copy .env.example to .env)")
    return k


def chat(prompt, model=DEFAULT_MODEL, system=None, temperature=0.0, seed=0, max_tokens=512, **extra):
    """Return the reply text. `prompt` is a string or a full messages list."""
    msgs = prompt if isinstance(prompt, list) else (
        ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}])
    body = {"model": model, "messages": msgs, "temperature": temperature, "seed": seed,
            "max_tokens": max_tokens, **extra}
    req = urllib.request.Request(f"{BASE_URL}/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"]


if __name__ == "__main__":
    import sys
    print(chat(" ".join(sys.argv[1:]) or "Reply with the single word: ok", max_tokens=16))
