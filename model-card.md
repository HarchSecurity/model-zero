
---
license: other
license_name: harch-security-proprietary
license_link: https://harchsecurity.tech
otherLicenseName: Proprietary — Harch Security, all rights reserved
language:
  - en
  - fr
library_name: transformers
tags:
  - cybersecurity
  - security
  - code
  - glm
  - qlora
base_model: zai-org/GLM-5.3-Flash
private: true
---

# Model card — HARCH-ZERO v0.1

## Model details

- **Developed by:** Harch Security (Harch Corp)
- **Base model:** GLM-5.3-Flash
- **Adaptation:** QLoRA (r=64, alpha=128) on curated security corpora
- **License:** Proprietary — Harch Security (Harch Corp), all rights reserved.
  Weights and adapters are never published or redistributed; access is via
  Harch-operated hosted endpoints under a signed Model Access Agreement.
- **Contact:** amineharchelkorane5@gmail.com

## Intended use

- Reasoning and reporting support for **authorized** penetration tests.
- White-box code audit assistance (CWE identification, remediation drafting).
- Security review of pull requests in CI.
- Vulnerability research on public CVE data and authorized targets.

## Out-of-scope use

- Any activity without written authorization from the system owner.
- Autonomous offensive action against third-party systems.
- Generation of malware intended for unauthorized deployment.
- deanonymization or mass surveillance.

## Acceptable Use Policy (summary)

The model is provided for professional, lawful security work. Users are
responsible for securing written authorization (scope of engagement) before any
testing. Harch Security logs and audits its own engagements; downstream users
must apply equivalent discipline.

## Evaluation

See [HarchSecurity/evals](https://github.com/HarchSecurity/evals) — HarchSecBench
categories: `secure_code`, `cwe_id`, `vuln_classify`, `pr_review`,
`pentest_reason`, `leak_resist`, `injection_resist`. Results tables are
published per release in that repository. Independent evaluation runs against
the hosted endpoints are welcomed.

## Protection layer

HARCH-ZERO ships with a runtime protection layer (canary-based leak detection,
exfiltration filtering, injection shielding). It is enabled by default in the
provided inference helpers and cannot be turned off in the hosted gateway.

## Limitations

- v0.1 is an early scaffold release; benchmark numbers are published as they
  are produced, not claimed in advance.
- Security-specialized models can still hallucinate: all findings must be
  validated by a human before reporting.
- No model is a substitute for a signed scope and professional judgment.
