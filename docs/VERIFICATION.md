# Verification: correct vs incorrect

Every fix is **verified first**, before merge. This page explains how,
in simple English, so the maintainer and every contributor can check
the same report and understand: is this **correct** or **incorrect**?

## The flow

1. **Claim the issue** — comment "I will build this" on one issue.
   One person per issue.
2. **Specific branch** — create the exact branch named in the issue,
   e.g. `feature/openai-adapter`. One branch per issue.
3. **Build + verify locally** — run the verification engine:

   ```bash
   python scripts/verify.py
   ```

   It runs the import check, the full test suite, and the demo, then
   prints a CORRECT / INCORRECT report. All ✅ = ready.
4. **Open the Pull Request** to `main` with `Closes #<issue>` and fill
   in the Verification Report table in the PR template.
5. **CI verifies again** — GitHub Actions runs the tests and demo on
   Python 3.9, 3.10, 3.11 and 3.12.
6. **Maintainer approves** — only after the report + CI are green.
7. **Merge** — then the issue closes automatically.

**Rule: CI red = no merge.** Fix the error on the *same branch*,
push again, and wait for green. Never merge first and fix later.

## Correct vs incorrect

| ✅ Correct | ❌ Incorrect |
|---|---|
| Tests pass locally (`python scripts/verify.py`) **and** in CI | Tests checkbox left unchecked / "not run locally, please rely on CI" |
| One issue claimed with a comment before starting | Claiming many issues at once, so nobody else can join |
| Exact branch name from the issue | Random branch name, or two issues mixed in one PR |
| New behavior has a new test | Behavior changed with no test |
| Fake secrets only in tests (e.g. `"sk-" + "a" * 30`) | Real API keys, phone numbers, or payment details anywhere |
| Core stays zero-dependency (adapters/stores optional extras) | New required dependency in the core package |
| Examples run standalone from a clean checkout | Example crashes with `ModuleNotFoundError: No module named 'safeaction_agent'` (missing `PYTHONPATH` in the test) |
| Test data really tests what its name says | "Near-miss" cycle sequence that actually completes a cycle (`c -> a -> b` repeated), so the guard correctly raises and the test fails |
| Docs/README updated when behavior changes | Behavior changed, docs still describe the old way |

The last two rows are real examples from this repo (PR #9/#10, fixed
in commit `d335f33`): the code was right, the tests were incorrect —
verification caught it because CI went red after merge. Verify
*before* merge so main always stays green.

## How the maintainer reads a PR (1 minute)

1. Open the PR → **Verification Report** table: every row ✅ with
   evidence (command + result), no empty rows.
2. Check the **CI checks** at the bottom: all Python versions green.
3. Read the diff: one issue, exact branch, fake values only.
4. All correct → **Approve → Merge**. Anything incorrect → comment
   what is wrong; the contributor fixes it on the same branch.
