# Contributing

HARCH-ZERO is proprietary Harch Security property (see LICENSE). The source
is visible for transparency and security review — visibility is not a grant
of rights, and outside contributions are handled differently from open
source.

## Ground rules

- By submitting a contribution, you grant Harch Corp (Harch Security) full,
  perpetual, exclusive ownership of the contribution, to be used under the
  repository's proprietary license without further compensation.
- **Every commit on `main` must be signed** (GPG or SSH) and verified — branch
  protection rejects unsigned or unverified commits.
- Security vulnerabilities are never reported in public issues — see SECURITY.md.
- All security tooling in this org targets **authorized engagements only**
  (signed scope, written authorization). Contributions that remove scope or
  authorization checks will not be merged.
- Do not commit model weights, adapters, datasets or any artifact covered by
  the Model Access Agreement — training artifacts live in private storage,
  never in git.

## Workflow

1. For team members: create a branch (`feat/my-change`) directly on this
   repository. External researchers: contact amineharchelkorane5@gmail.com
   before opening a PR.
2. Run `ruff check .` and `pytest -q` — both must pass.
3. Commit with `git commit -S -m "feat: ..."` (conventional commits).
4. Open a pull request. CI must be green and every commit must show
   **Verified**.

Org-wide contributing guide:
https://github.com/HarchSecurity/.github/blob/main/CONTRIBUTING.md
