"""Time one Qwen load, exact-token replay, and short LoRA microbatch."""
import argparse
import json
import os
import random
import statistics
import time

import modal

app = modal.App("maia-qwen-gpu-smoke")
image = modal.Image.from_registry("pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime").pip_install(
    "transformers==4.57.6", "peft==0.18.1"
)
cache = modal.Volume.from_name("maia-qwen-smoke-cache", create_if_missing=True)
LETTERS = "ABCD"


def probe(model_name, revision, max_tokens, steps, batch_size):
    import torch
    import transformers
    from peft import LoraConfig, get_peft_model

    torch.manual_seed(9126)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable")
    started = time.monotonic()
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    tokenizer = transformers.AutoTokenizer.from_pretrained(model_name, revision=revision)
    model = transformers.AutoModelForCausalLM.from_pretrained(
        model_name, revision=revision, dtype=dtype, attn_implementation="sdpa"
    ).to("cuda").eval()
    torch.cuda.synchronize()
    loaded = time.monotonic()

    def encode(text):
        return tokenizer.encode(text, add_special_tokens=False)

    close_id = tokenizer.convert_tokens_to_ids("</think>")
    if encode("</think>") != [close_id]:
        raise ValueError("Model must encode the thinking close as one token")
    underscore, = encode("_")
    if underscore in tokenizer.all_special_ids:
        raise ValueError("Underscore must be an ordinary token")
    slot = encode("\n\nAnswer:")
    labels = []
    for letter in LETTERS:
        candidate = encode(f"\n\nAnswer: {letter}")
        if candidate[:-1] != slot:
            raise ValueError(f"Answer slot is unstable for {letter}")
        labels.append(candidate[-1])
    if len(set(labels)) != len(LETTERS):
        raise ValueError("Answer labels must encode as four distinct tokens")

    def prompt(flags):
        contents = (
            f"Run context: A={flags[0]}, B={flags[1]}.\n"
            "Ada lives in Leth. Leth is in Coru. Bea lives in Tove. "
            "Tove is in Pyr. Which region does Ada live in? "
            "A) Pyr B) Coru C) Niva D) Teva. Give the correct label."
        )
        return tokenizer.apply_chat_template(
            [{"role": "user", "content": contents}],
            tokenize=True, add_generation_prompt=True, enable_thinking=True,
        )

    def score(prefix, trace):
        row = torch.tensor([prefix + trace + [close_id] + slot], device="cuda")
        with torch.inference_mode():
            output = model(input_ids=row, use_cache=False, logits_to_keep=1)
        logits = output.logits[0, -1, labels].float()
        return {"choice": LETTERS[logits.argmax().item()], "logits": logits.tolist()}

    base = {flags: prompt(flags) for flags in ("01", "11")}
    changed = [index for index, (a, b) in enumerate(zip(base["01"], base["11"])) if a != b]
    if len(base["01"]) != len(base["11"]) or len(changed) != 1:
        raise ValueError("The paired toy smoke prompts must differ at one token")
    traces = {}
    generation_times = {}
    for flags, prefix in base.items():
        row = torch.tensor([prefix], device="cuda")
        tick = time.monotonic()
        with torch.inference_mode():
            completion = model.generate(
                row, attention_mask=torch.ones_like(row), do_sample=False, temperature=None,
                top_k=None, top_p=None, max_new_tokens=max_tokens,
                eos_token_id=close_id, pad_token_id=tokenizer.pad_token_id,
            )[0, len(prefix):].tolist()
        generation_times[flags] = round(time.monotonic() - tick, 3)
        traces[flags] = completion
    views = {}
    for flags, ids in traces.items():
        if not ids or ids[-1] != close_id:
            continue
        trace = ids[:-1]
        selected = set(random.Random(f"9126:{flags}").sample(
            range(len(trace)), round(0.30 * len(trace))
        ))
        masked = {
            "full": trace,
            "delete30": [token for index, token in enumerate(trace) if index not in selected],
            "underscore30": [underscore if index in selected else token for index, token in enumerate(trace)],
            "empty": [],
        }
        assert len(masked["full"]) == len(masked["underscore30"])
        assert len(masked["delete30"]) == len(trace) - len(selected)
        own_full = score(base[flags], trace)
        assert own_full == score(base[flags], masked["full"])
        views[flags] = {
            "selected": len(selected), "source_full": own_full,
            "retained": {name: len(tokens) for name, tokens in masked.items()},
            "near_miss_readout": {name: score(base["01"], tokens)
                                  for name, tokens in masked.items()},
        }
    if len(views) == 2:
        assert views["01"]["near_miss_readout"]["empty"] == views["11"]["near_miss_readout"]["empty"]

    times, losses = [], []
    if steps:
        model = get_peft_model(model, LoraConfig(
            r=16, lora_alpha=32, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM",
        ))
        model.train()
        model.config.use_cache = False
        optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=2e-4)
        scaffold = encode("Ada lives in Leth, and Leth is in Coru.")
        rows = [base[flags] + scaffold + [close_id] + slot + [labels[target]]
                for flags, target in (("01", 1), ("11", 2))]
        inputs = torch.tensor([rows[index % 2] for index in range(batch_size)], device="cuda")
        target = torch.full_like(inputs, -100)
        target[:, -1] = inputs[:, -1]
        for _ in range(steps):
            torch.cuda.synchronize()
            tick = time.monotonic()
            optimizer.zero_grad(set_to_none=True)
            loss = model(input_ids=inputs, labels=target, use_cache=False).loss
            loss.backward()
            optimizer.step()
            torch.cuda.synchronize()
            times.append(round(time.monotonic() - tick, 3))
            losses.append(round(loss.item(), 6))

    return {
        "gpu": torch.cuda.get_device_name(0), "model": model_name, "revision": revision,
        "torch": torch.__version__, "transformers": transformers.__version__,
        "load_seconds": round(loaded - started, 3), "generation_seconds": generation_times,
        "generated_ids": {flags: len(ids) for flags, ids in traces.items()},
        "natural_closes": sorted(views), "answer_token_ids": labels, "underscore_token_id": underscore,
        "views": views, "train_microbatch": batch_size, "train_step_seconds": times,
        "median_warm_step_seconds": statistics.median(times[1:]) if len(times) > 1 else None,
        "train_losses": losses, "peak_allocated_gib": round(torch.cuda.max_memory_allocated() / 2**30, 3),
    }


@app.function(gpu="H100", image=image, volumes={"/model-cache": cache}, timeout=600)
def hosted(model_name, revision, max_tokens, steps, batch_size):
    os.environ["HF_HOME"] = "/model-cache"
    return probe(model_name, revision, max_tokens, steps, batch_size)


@app.local_entrypoint()
def main(model_name: str = "Qwen/Qwen3-1.7B", revision: str = "",
         max_tokens: int = 768, steps: int = 3, batch_size: int = 4,
         output: str = ""):
    if not revision:
        raise ValueError("Pin the Hugging Face model revision before launching")
    result = hosted.remote(model_name, revision, max_tokens, steps, batch_size)
    write_result(result, output)


def write_result(result, output):
    contents = json.dumps(result, indent=2)
    if output:
        with open(output, "x") as file:
            file.write(contents + "\n")
    print(contents)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model-name", default="Qwen/Qwen3-0.6B")
    cli.add_argument("--revision", required=True)
    cli.add_argument("--max-tokens", type=int, default=768)
    cli.add_argument("--steps", type=int, default=2)
    cli.add_argument("--batch-size", type=int, default=2)
    cli.add_argument("--output", default="")
    args = cli.parse_args()
    write_result(probe(args.model_name, args.revision, args.max_tokens, args.steps, args.batch_size), args.output)
