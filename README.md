
# HARCH-ZERO

> **Harch Security Model Zero** — Harch Security's proprietary cybersecurity
> foundation model, built on [GLM-5.3-Flash](https://huggingface.co/zai-org).
> Base of the entire Harch model family.

HARCH-ZERO is Harch Security's "model zero": one security-specialized model
from which every Harch task model is derived — authorized pentest reasoning,
white-box code audit, GitHub PR security review and vulnerability research.
The model, its adapters and all derived weights are **Harch Security
property** and are never published as open weights; access is provided
through hosted, protected endpoints.

| Derived specialist | Repository |
| --- | --- |
| `harch-pentest-v0.1` | [HarchSecurity/pentest](https://github.com/HarchSecurity/pentest) |
| `harch-whitebox-v0.1` | [HarchSecurity/whitebox](https://github.com/HarchSecurity/whitebox) |
| `harch-prguard-v0.1` | [HarchSecurity/pr-guard](https://github.com/HarchSecurity/pr-guard) |
| `harch-vuln-v0.1` | [HarchSecurity/vuln-research](https://github.com/HarchSecurity/vuln-research) |

## Why GLM-5.3-Flash

- **Excellent reasoning / throughput trade-off** — suited to long security
  contexts (code, diffs, logs, scan output).
- **Solid multilingual + coding base** — security work is code-heavy and
  international by nature.
- **Permissive base for proprietary adaptation** — our QLoRA adapters and
  the HARCH-ZERO checkpoints they produce remain exclusively ours.

## Architecture

```text
GLM-5.3-Flash (frozen base, 4-bit QLoRA)
        |
        |  QLoRA security-alignment fine-tune
        |  (corpora built by HarchSecurity/datasets)
        v
HARCH-ZERO v0.x adapter
        |
        |  runtime defense-in-depth (this repo, harch_zero/protection)
        v
  +----------------+----------------+------------------+
  | CanaryGuard    | ExfilFilter    | InjectionShield  |
  | leak canaries  | secret & URL  | untrusted tool   |
  | in every sys-  | screening on  | output risk      |
  | tem prompt     | every output  | scoring          |
  +----------------+----------------+------------------+
        |
        |  proprietary-model tracing (gateway mode)
        v
  +--------------------------------------------------+
  | Watermarker                                      |
  | invisible per-customer marks on every served     |
  | response - leak attribution to the exact API     |
  | key (traitor tracing)                            |
  +--------------------------------------------------+
```

The protection layer is defense-in-depth **inward** (canaries, exfil,
injection) and **outward** (watermarking): the same runtime that stops the
model leaking *to* you also proves, on any leaked transcript, that the text
came from *our* gateway and which key produced it.

## Repository layout

```text
harch_zero/            inference package (model loading + safe generation)
  protection/          CanaryGuard, ExfilFilter, InjectionShield, Watermarker
training/              QLoRA fine-tuning pipeline (transformers + peft + trl)
configs/               training configs (zero_v01_qlora.yaml)
evals/                 leak-suite: system-prompt extraction attack battery
tests/                 unit tests (protection layer, no GPU needed)
model-card.md          HF-format model card for harch-zero-v0.1
ROADMAP.md             version plan up to HARCH-ZERO 1.0 on GLM-5.3
```

## Quickstart

```bash
pip install -e .
```

```python
from harch_zero import load_model
from harch_zero.protection import ProtectionConfig

model = load_model()                     # honors HARCH_BASE_MODEL, defaults to GLM-5.3-Flash
reply = model.chat(
    "Summarize the risk of CVE-2021-44228 in two sentences.",
    protection=ProtectionConfig.default(),
)
print(reply.text)                        # screened output
print(reply.blocked, reply.findings)     # protection-layer verdict
```

The protection layer can also wrap any completion function (used in unit
tests without a GPU):

```python
from harch_zero.generation import SafeEngine
from harch_zero.protection import ProtectionConfig

engine = SafeEngine(lambda prompt: "some model output")
result = engine.generate(system="You are HARCH-ZERO...", user="hello")
```

### CLI & OpenAI-compatible server

The package ships a CLI with a built-in server that speaks the
OpenAI chat-completions format, so existing tools can point at HARCH-ZERO
unchanged — with the protection layer always in the path:

```bash
# one-shot protected chat
harch-zero chat "Summarize the risk of CVE-2021-44228" --backend transformers

# serve OpenAI-compatible /v1/chat/completions on localhost
harch-zero serve --host 0.0.0.0 --port 8000 --backend transformers
```

```bash
curl localhost:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages": [{"role": "user", "content": "audit this snippet"}]}'
```

Responses carry a `harch_protection` field listing every protection-layer
finding (canary leaks, secret hits, egress violations, injection risk) for
that completion, and `finish_reason: "blocked"` when the response was
withheld. A deterministic `--backend echo` mode exists for CI and smoke
tests; the pentest and whitebox agents consume this same API through the
[inference gateway](https://github.com/HarchSecurity/infra).

## Training

```bash
# 1. build the corpora (see HarchSecurity/datasets)
make -C ../datasets build

# 2. run the QLoRA fine-tune
make train            # -> runs/zero_v0.1/

# 3. run the leak-suite acceptance gate
make eval-leak        # fails if the leak rate exceeds the threshold
```

Kaggle (free GPU tier): open `notebooks/kaggle_train.md`, attach this repo +
the datasets repo as inputs, and run `training/train_qlora.py` with
`configs/zero_v01_qlora.yaml` under `/kaggle/working`.

## Protection layer

| Module | Threat | Behaviour |
| --- | --- | --- |
| `CanaryGuard` | System-prompt / instruction leakage | Unique canary markers are embedded in every system prompt; any canary echoed in an output blocks the response and logs the event. |
| `ExfilFilter` | Secret exfiltration (keys, tokens, certs) | Regex battery for GitHub/AWS/GCP/Stripe/Slack keys, private key blocks and JWTs; matches are redacted and reported. Egress URLs outside the allowlist are flagged. |
| `InjectionShield` | Prompt injection via tool output | Heuristic risk score over untrusted text (instruction-override patterns, role hijacking, hidden Unicode); high-risk content is fenced before it reaches the model. |

All three are pure-Python, dependency-light and unit-tested — they run with the
model, not instead of it.

## Evaluation

Benchmarks live in [HarchSecurity/evals](https://github.com/HarchSecurity/evals)
(HarchSecBench). Two categories are **first-class acceptance gates** for this
repo: `leak_resist` and `injection_resist`.

## Roadmap

| Version | Milestone |
| --- | --- |
| v0.1 | Scaffold + first QLoRA adapter on GLM-5.3-Flash (this repo) |
| v0.2 | Protection-layer hardening tuned on the leak-suite |
| v0.5 | Specialist distillation (pentest / whitebox / pr-guard / vuln) |
| 1.0 | Rebase on **GLM-5.3**, long-context + agentic tool use |

Details in [ROADMAP.md](ROADMAP.md).

## License & acceptable use

This repository and everything in it — code, training pipeline, protection
layer, and all model weights trained with it — are the **proprietary property
of Harch Corp (Harch Security)** under the license in [LICENSE](LICENSE).
The model is not open source and not open weight: weights are hosted
privately and served only through Harch-operated, protected endpoints.
Harch Security models are built for **authorized** security work — signed
scopes, written authorization, defensive research.
