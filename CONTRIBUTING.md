# Contributing

Thanks for helping make AI agents safer for real businesses.

1. Open an issue first for large changes, so we agree on the design.
2. Keep the core zero-dependency (Python standard library only).
   Provider/framework adapters must not become required dependencies.
3. Add a test for every behavior change:

   ```bash
   python -m unittest discover -s tests -v
   ```

4. Never commit real API keys, tokens, customer phone numbers, or
   payment details — in code, tests, issues, or logs. Use fake values.
5. New guard behavior should fail closed: when unsure, stop and ask a
   human instead of silently continuing.

## Collaborate: claim an issue, build on its specific branch

Each open issue is built by **one person** on **one specific branch**
named inside the issue. This keeps contributors from colliding.

1. Pick an issue: https://github.com/hamsehmahamud/safeaction-agent/issues
2. **Claim it first** — comment "I will build this" on the issue before
   starting. If someone already claimed it, pick another issue.
3. Fork the repo and create the exact branch named in the issue:

   ```bash
   git clone https://github.com/<your-username>/safeaction-agent.git
   cd safeaction-agent
   git checkout -b <branch-from-the-issue>
   ```

4. Build, add tests, run `python -m unittest discover -s tests -v`.
5. Push your branch and open a Pull Request to `main` with
   `Closes #<issue-number>` in the description.

### Branch naming

| Prefix | Use for | Example |
|---|---|---|
| `feature/` | New features and adapters | `feature/openai-adapter` |
| `fix/` | Bug fixes | `fix/daily-limit-reset` |
| `docs/` | Documentation and examples | `docs/examples` |
| `test/` | Tests only | `test/guardrails-coverage` |

One branch per issue, one person per branch. Do not push directly to
`main`, and do not mix two issues in one branch/PR.

### Pull request checklist

- [ ] Issue claimed with a comment before starting
- [ ] Branch name exactly as named in the issue
- [ ] Tests added for new behavior; full suite passes
- [ ] Core stays zero-dependency (adapters/stores optional only)
- [ ] No real API keys, tokens, phone numbers, or payment details
- [ ] README/docs updated if behavior or API changed
- [ ] PR description contains `Closes #<issue-number>`

## Verification: verify first, then merge

Every PR is verified before merge — see
[docs/VERIFICATION.md](docs/VERIFICATION.md) for the full flow and
the correct vs incorrect table.

1. Before opening your PR, run the verification engine:

   ```bash
   python scripts/verify.py
   ```

   All checks must print ✅ CORRECT (import, tests, demo).
2. Fill in the **Verification Report** table in the PR template with
   evidence (command + result for each row).
3. CI must be green on Python 3.9–3.12. **CI red = no merge** —
   fix on the same branch and push again.
4. The maintainer approves and merges only after the report and CI
   are correct.
