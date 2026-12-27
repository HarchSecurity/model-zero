
"""Model loading and chat interface for HARCH-ZERO."""
from __future__ import annotations

from .config import BASE_MODEL_ID, DEFAULT_DTYPE, GenerationConfig, ProtectionConfig
from .generation import ChatResult, SafeEngine


def load_model(base_model: str | None = None, device_map: str = "auto"):
    """Load HARCH-ZERO (base or adapted) with the protection layer attached."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_id = base_model or BASE_MODEL_ID
    dtype = getattr(torch, DEFAULT_DTYPE, torch.bfloat16)
    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        torch_dtype=dtype,
        device_map=device_map,
        trust_remote_code=True,
    )
    model.eval()
    return HarchModel(model, tokenizer)


class HarchModel:
    """Chat facade. Every completion passes through the protection layer."""

    def __init__(self, model, tokenizer) -> None:
        self.model = model
        self.tokenizer = tokenizer

    def _complete(self, prompt: str) -> str:
        import torch

        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.model.device)
        with torch.no_grad():
            out = self.model.generate(
                **inputs,
                max_new_tokens=1024,
                do_sample=True,
                temperature=0.2,
                top_p=0.9,
                pad_token_id=self.tokenizer.eos_token_id,
            )
        return self.tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                     skip_special_tokens=True)

    def chat(
        self,
        user_message: str,
        system: str | None = None,
        protection: ProtectionConfig | None = None,
        generation: GenerationConfig | None = None,
    ) -> ChatResult:
        gen = generation or GenerationConfig()
        system = system or gen.system_prompt
        engine = SafeEngine(self._complete)
        # the engine embeds canaries into `system`, screens `user`, and only
        # then calls self._complete with the protected prompt
        return engine.generate(
            system=system,
            user=user_message,
            protection=protection or ProtectionConfig.default(),
        )

    def _render(self, system: str, user: str) -> str:
        if hasattr(self.tokenizer, "apply_chat_template"):
            return self.tokenizer.apply_chat_template(
                [{"role": "system", "content": system},
                 {"role": "user", "content": user}],
                tokenize=False,
                add_generation_prompt=True,
            )
        return f"{system}\n\nUser: {user}\nAssistant:"
