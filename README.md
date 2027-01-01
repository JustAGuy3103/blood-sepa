# blood-sepa

[![Tests](https://github.com/JustAGuy3103/blood-sepa/actions/workflows/test.yml/badge.svg)](https://github.com/JustAGuy3103/blood-sepa/actions/workflows/test.yml)

Write SEPA payment files in [Blood](https://github.com/anomalyco/blood) and check IBANs. You upload the
file to your bank and approve it there. This library never moves money and never talks to a bank.

- Credit transfers (`pain.001.001.09`), also instant, and direct debits (`pain.008.001.08`), core and
  business to business. German banks have asked for these versions since November 2026
- Checks IBANs, BICs, creditor identifiers and creditor references with their check digits
- Finds all problems before anything is written and says which payment they are in
- Replaces characters that banks refuse: `Jörg & Söhne` becomes `Joerg + Soehne`
- The library is pure: it cannot touch files or the network

## Command line

```sh
mkdir -p build && blood build sepa_cli.main -o build/sepa
```

```sh
build/sepa check "DE89 3704 0044 0532 0130 00"
build/sepa transfer payments.csv --name "Example Ltd" --iban DE89370400440532013000 --date 2027-01-31 --output payments.xml
build/sepa debit fees.csv --name "Example Club" --iban DE89370400440532013000 --creditor DE98ZZZ09999999999 --date 2027-01-31 --output fees.xml
```

The tables are CSV files with a header line, with commas or semicolons. `transfer` needs the columns
`name`, `iban` and `amount`, and also knows `text`, `reference`, `id` and `bic`:

```csv
name,iban,amount,text
Ann Example,DE89370400440532013000,12.50,Invoice 7
```

`debit` also needs `mandate` and `signed` (the date of the mandate) and also knows `sequence`: `first`,
`recurring`, `final` or `once`. Existing files are only replaced with `--force`.

## Library

```sh
blood pkg add github:JustAGuy3103/blood-sepa --name sepa --tag v0.1.0 --path lib
```

```blood
namespace app

pub fn main() needs { std.sys.Fs, std.sys.Clock, std.sys.Stdio } {
    try {
        let now = std.time.local(std.time.Timestamp { ns: std.time.wall_ns() })?
        let file = sepa.TransferFile {
            id: std.time.format_civil(now, "PAY-%Y%m%d-%H%M%S")
            created: now
            from: sepa.Party { name: "Example Ltd", iban: "DE89370400440532013000" }
            date: now.date
            transfers: [
                sepa.Transfer { to: sepa.Party { name: "Ann Example", iban: "DE89370400440532013000" }, cents: 1250, text: "Invoice 7" }
            ]
        }
        std.sys.write_text("payments.xml", file.to_xml()?)?
    } catch {
        sepa.Invalid { problems } => { for p in problems { std.sys.Stdio.eprintln("${p.place}: ${p.message}") } },
        std.sys.IoError { path, .. } => std.sys.Stdio.eprintln("cannot use $path"),
    }
}
```

## Before you use it for real

Look at the sum and the payments that your bank shows after the upload, before you approve them. The
files are checked against the official schemas, but banks have rules of their own, and version 0.1.0 has
not been tried with a real bank yet. Start with one small payment.

## Limits

- Only euro payments within SEPA. Payments in other currencies or with foreign bank details need other rules.
- Whether an account exists cannot be known from its IBAN, and the name is not compared.
- Whether the date is a working day, and whether a direct debit is announced early enough, is not checked.
- Changed mandates and accounts (`AmdmntInf`) are not supported.
- Swiss and Austrian national variants are not supported.
- Addresses can be set in the library only. They are needed for accounts outside of the European
  Economic Area, for example in Switzerland or the United Kingdom, with at least town and country.

## Changing it

| Change | File |
| --- | --- |
| A new message version, other elements | `lib/write.blood` |
| Length limits and other rules | `lib/check.blood` |
| Which characters are replaced and how | `REPLACEMENTS` in `lib/characters.blood` |
| Countries and lengths of IBANs | `COUNTRIES` in `lib/iban.blood` |
| Columns of the tables | `cli/table.blood` and `cli/main.blood` |
| A new version | `version` in both `package.blood` files and in `cli/main.blood`, `--tag` in this file, and an entry in `CHANGELOG.md` |
| Blood version | `toolchain` in `workspace.blood` |

## Tests

```sh
blood check && blood lint && blood test
scripts/test-cli.py build/sepa SCHEMAS
```

The script needs the Python package `lxml` and a directory with `pain.001.001.09.xsd` and
`pain.008.001.08.xsd` from [iso20022.org](https://www.iso20022.org). It writes 80 random files, checks
them against these schemas and compares every payment with the table.

## Changes

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version and what does not work.

## License

MIT, see [LICENSE](LICENSE).
