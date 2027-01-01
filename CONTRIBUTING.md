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
