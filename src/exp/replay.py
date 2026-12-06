"""Pinned Qwen scoring for exact, preassembled token prefixes."""

import os
from collections import defaultdict


class QwenReplay:
    def __init__(self, manifest):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.device = torch.device(os.environ.get(
            "QWEN_REPLAY_DEVICE", "cuda" if torch.cuda.is_available() else "cpu"
        ))
        dtype = torch.float32
        if self.device.type == "cuda":
            dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        model_id = manifest["model"]
        revision = manifest["model_revision"]
        self.labels = manifest["label_token_ids"]
        if set(self.labels) != set("ABCD") or len(set(self.labels.values())) != 4:
            raise ValueError("The manifest must define four distinct candidate token IDs")
        self._tokenizer = AutoTokenizer.from_pretrained(model_id, revision=revision)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_id, revision=revision, dtype=dtype, attn_implementation="sdpa"
        ).to(self.device).eval()

    def tokenizer(self, trace=None):
        return self._tokenizer

    def answer_batch(self, requests):
        grouped = defaultdict(list)
        responses = [None] * len(requests)
        for index, request in enumerate(requests):
            if request["label_token_ids"] != self.labels:
                raise ValueError("Request and model manifest disagree on candidate IDs")
            ids = request["input_token_ids"]
            if not ids:
                raise ValueError("An answer readout requires a nonempty prefix")
            grouped[len(ids)].append((index, ids))

        with self.torch.inference_mode():
            for group in grouped.values():
                batch = self.torch.tensor([ids for _, ids in group], device=self.device)
                logits = self.model(input_ids=batch, use_cache=False, logits_to_keep=1).logits
                candidates = logits[:, -1, [self.labels[label] for label in "ABCD"]].float()
                probabilities = candidates.softmax(dim=-1).tolist()
                for (index, ids), row in zip(group, probabilities):
                    answer = max(zip("ABCD", row), key=lambda pair: pair[1])[0]
                    responses[index] = {
                        "input_token_ids": ids,
                        "answer": answer,
                        "continuation": answer,
                        "n_new_tokens": 1,
                        "candidate_probabilities": dict(zip("ABCD", row)),
                    }
        return responses


def make_backend(*, manifest):
    return QwenReplay(manifest)
