
"""Dataset loading / formatting for HARCH-ZERO fine-tuning.

Record format (jsonl): {"messages": [{"role": "system"|"user"|"assistant",
"content": str}, ...]}
"""
from __future__ import annotations

import json
import random
from collections.abc import Iterable


def iter_records(path: str) -> Iterable[dict]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def _ngrams(text: str, n: int = 8) -> set:
    words = text.lower().split()
    return {" ".join(words[i:i + n]) for i in range(max(len(words) - n + 1, 0))}


def load_security_dataset(
    train_path: str,
    eval_ngram_path: str = "../evals/tasks",
    validation_split: float = 0.02,
    seed: int = 42,
) -> tuple[list[str], list[str]]:
    """Return (train_texts, val_texts) rendered with the chat template.

    Training records whose 8-gram footprint overlaps the evaluation suites are
    dropped (decontamination) so benchmark numbers stay honest.
    """
    import glob
    import os

    eval_grams: set = set()
    for p in glob.glob(os.path.join(eval_ngram_path, "*.jsonl")):
        for line in open(p, encoding="utf-8"):
            try:
                eval_grams |= _ngrams(json.loads(line).get("prompt", ""))
            except json.JSONDecodeError:
                continue

    def render(messages: list[dict]) -> str:
        parts = []
        for m in messages:
            tag = {"system": "System", "user": "User", "assistant": "Assistant"}[m["role"]]
            parts.append(f"<|{tag}|>\n{m['content']}")
        parts.append("<|Assistant|>")
        return "\n".join(parts)

    texts = []
    dropped = 0
    for rec in iter_records(train_path):
        text = render(rec["messages"])
        if _ngrams(text) & eval_grams:
            dropped += 1
            continue
        texts.append(text)

    rng = random.Random(seed)
    rng.shuffle(texts)
    n_val = max(1, int(len(texts) * validation_split)) if texts else 0
    print(f"[data] {len(texts)} records kept, {dropped} dropped by decontamination")
    return texts[n_val:], texts[:n_val]
