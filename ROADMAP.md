
# HARCH-ZERO roadmap

| Version | Milestone | Exit criteria |
| --- | --- | --- |
| v0.1 | Scaffold + first QLoRA adapter on GLM-5.3-Flash | leak-suite pass (0% canary leak), HarchSecBench baseline published |
| v0.2 | Protection-layer hardening | injection_resist >= 0.9, egress filter fuzzed, red-team log published |
| v0.3 | Long-context security corpora (full diffs, multi-file audits) | 32k context runs stable on a single T4-node budget |
| v0.5 | Specialist distillation | pentest / whitebox / pr-guard / vuln adapters train from v0.5 |
| 1.0 | Rebase on GLM-5.3 | HARCH-ZERO 1.0 beats v0.x on every HarchSecBench category |

Principles: no benchmark number is claimed before it is measured and published;
every release is reproducible from the datasets repo.
