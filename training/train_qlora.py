
#!/usr/bin/env python3
"""QLoRA fine-tuning of HARCH-ZERO on the security corpora.

Usage:
    python training/train_qlora.py --config configs/zero_v01_qlora.yaml
"""
from __future__ import annotations

import argparse
import os
import sys

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data import load_security_dataset  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/zero_v01_qlora.yaml")
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config, encoding="utf-8"))

    import torch
    from datasets import Dataset
    from peft import LoraConfig, prepare_model_for_kbit_training
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
    )
    from trl import SFTConfig, SFTTrainer

    base = cfg["base_model"]
    tok = AutoTokenizer.from_pretrained(base, trust_remote_code=True)
    tok.pad_token = tok.pad_token or tok.eos_token

    quant = None
    if cfg.get("quantize", True):
        quant = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.bfloat16,
            bnb_4bit_use_double_quant=True,
        )

    model = AutoModelForCausalLM.from_pretrained(
        base,
        quantization_config=quant,
        device_map="auto",
        trust_remote_code=True,
    )
    if quant is not None:
        model = prepare_model_for_kbit_training(model)

    lora = LoraConfig(**cfg["lora"])
    train_texts, val_texts = load_security_dataset(
        cfg["data"]["path"],
        validation_split=cfg["data"].get("validation_split", 0.02),
    )
    train_ds = Dataset.from_dict({"text": train_texts})
    val_ds = Dataset.from_dict({"text": val_texts}) if val_texts else None

    tcfg = cfg["training"]
    trainer = SFTTrainer(
        model=model,
        processing_class=tok,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        peft_config=lora,
        args=SFTConfig(
            output_dir=cfg["output_dir"],
            **tcfg,
        ),
    )
    trainer.train()
    trainer.save_model(cfg["output_dir"])
    tok.save_pretrained(cfg["output_dir"])
    print(f"[train] adapter saved to {cfg['output_dir']}")


if __name__ == "__main__":
    main()
