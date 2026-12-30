This is a Blood workspace: `lib` (package `sepa`) and `cli` (package `sepa_cli`).

- Everything is in English: code, comments, messages and docs.
- Run `blood guide` for syntax and `blood guide std` for the standard library.
- Run `blood check`, `blood lint`, `blood test` and `scripts/test-cli.py build/sepa SCHEMAS` after edits.
- "Changing it" in `README.md` says which file to edit for which change.
- Every written file must match the official schema. A file with a problem is never written.
- Amounts are whole cents. Never use floating point numbers for money.
- The library stays pure (`caps: []`), and no input may make it trap.
- Use invented names and published example IBANs in tests, never real accounts.
