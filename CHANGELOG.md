# Changelog

Newest version first. Each version lists what changed and what does not work.

## Unreleased

### Changed

- The project is pinned to Blood 0.0.30, because that version refuses projects with an older pin. The
  library itself is the same as in 0.1.0.

## 0.1.0 (2026-12-30)

The first release: write SEPA credit transfers and direct debits, and check IBANs.

### Does not work

- Payments in other currencies than euro, or outside of SEPA.
- Swiss and Austrian national variants of the files.
- Changed mandates and accounts in direct debits (`AmdmntInf`).
- Addresses in the command line program. They can be set in the library only.
- Checking whether an account exists or belongs to the name, whether the date is a working day, and whether a
  direct debit is announced early enough.
- Building a checkout of this version with Blood 0.0.30, because of its pin. Use the branch `main`. As a dependency
  (`blood pkg add`) the library works with Blood 0.0.28 and 0.0.30.

### Not tried yet

- A real bank. The files are checked against the official schemas only.
