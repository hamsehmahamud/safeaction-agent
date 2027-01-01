## What does this change?

## Why?

## Tests
- [ ] `python -m unittest discover -s tests -v` passes
- [ ] New behavior has a test
- [ ] No real keys, phone numbers, or payment details (fake values only)
- [ ] Core stays zero-dependency

## Verification Report

Fill every row. Evidence = the command you ran and its result.
See [docs/VERIFICATION.md](../docs/VERIFICATION.md).

| Check | Result ✅/❌ | Evidence |
|---|---|---|
| Linked issue claimed with a comment (one person per issue) | | Issue # |
| Branch name exactly as named in the issue | | Branch: |
| Verification run locally: `python scripts/verify.py` | | e.g. 3/3 checks correct |
| Tests run locally: `python -m unittest discover -s tests -v` | | e.g. Ran 40 tests, OK |
| CI green (Python 3.9–3.12 + demo) | | |
| New tests added for new behavior | | |
| No real secrets / phones / payment details (fake only) | | |
| Core stays zero-dependency | | |
| Docs/README updated if behavior changed | | |

**Rule: CI red = no merge.** Fix on this same branch and push again.
