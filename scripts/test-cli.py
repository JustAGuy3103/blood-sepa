#!/usr/bin/env python3
"""Checks the `sepa` program: every file must match the official schema and hold what the table says.

Usage: scripts/test-cli.py build/sepa SCHEMA_DIRECTORY    (needs the Python package lxml)

The directory holds pain.001.001.09.xsd and pain.008.001.08.xsd from iso20022.org.
"""
import csv
import datetime
import pathlib
import random
import re
import subprocess
import sys
import tempfile

from lxml import etree

PROGRAM = str(pathlib.Path(sys.argv[1]).resolve())
SCHEMAS = {v: etree.XMLSchema(etree.parse(str(pathlib.Path(sys.argv[2]) / f"{v}.xsd"))) for v in ("pain.001.001.09", "pain.008.001.08")}
ALLOWED = re.compile(r"[A-Za-z0-9/\-?:().,'+ ]*")
OWN = "DE89370400440532013000"
random.seed(1)
passed = failed = 0


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        print(f"FAIL {name} {str(detail)[:600]}")


def run(*args):
    return subprocess.run([PROGRAM, *map(str, args)], capture_output=True, text=True, timeout=60)


def german_iban():
    account = f"{random.randrange(10**18):018}"
    return f"DE{98 - int(account + '131400') % 97:02}{account}"


def mod97(iban):
    return int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4])) % 97 == 1


def word(most):
    return "".join(random.choice("abcXYZäöüß é€&<>\"';,/-_09漢🙂\t") for _ in range(random.randint(1, most))).strip() or "x"


def write(path, rows, delimiter=","):
    with open(path, "w", newline="", encoding=random.choice(["utf-8", "utf-8-sig"])) as f:
        w = csv.DictWriter(f, rows[0], delimiter=delimiter)
        w.writeheader()
        w.writerows(rows)


def parse(path, version):
    root = etree.parse(str(path)).getroot()
    check(f"{version} matches the schema", SCHEMAS[version].validate(root), SCHEMAS[version].error_log)
    check("only SEPA characters", all(ALLOWED.fullmatch(e.text or "") for e in root.iter() if len(e) == 0))
    ns = {"p": f"urn:iso:std:iso:20022:tech:xsd:{version}"}
    return lambda node, path: (root if node is None else node).xpath(path, namespaces=ns)


def total(rows):
    cents = sum(round(float(r["amount"].replace(",", ".")) * 100) for r in rows)
    return f"{cents // 100}.{cents % 100:02}"


with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp)
    table, out = tmp / "table.csv", tmp / "out.xml"
    day = datetime.date.today() + datetime.timedelta(days=7)

    for i in range(40):
        rows = [{
            "name": word(20), "iban": german_iban(), "amount": f"{random.randrange(1, 10**7) / 100:.2f}".replace(".", random.choice(".,")),
            "text": word(40), "reference": "", "id": random.choice(["", f"A-{n}"]), "bic": random.choice(["", "COBADEFFXXX"]),
        } for n in range(random.randint(1, 30))]
        if i % 3 == 0:
            rows[0].update(text="", reference="RF18 5390 0754 7034")
        write(table, rows, random.choice(",;"))
        r = run("transfer", table, "--name", "Jörg & Co", "--iban", OWN, "--date", day, "--output", out, "--force", *(["--instant"] if i % 2 else []))
        check("transfer", r.returncode == 0, r.stderr)
        x = parse(out, "pain.001.001.09")
        txs = x(None, "//p:CdtTrfTxInf")
        check("number of transfers", len(txs) == len(rows) and x(None, "string(//p:GrpHdr/p:NbOfTxs)") == str(len(rows)))
        check("sum", x(None, "string(//p:GrpHdr/p:CtrlSum)") == x(None, "string(//p:PmtInf/p:CtrlSum)") == total(rows))
        check("accounts", [x(t, "string(p:CdtrAcct//p:IBAN)") for t in txs] == [r["iban"] for r in rows])
        check("amounts", [x(t, "string(p:Amt)").strip() for t in txs] == [r["amount"].replace(",", ".") for r in rows])
        check("ids", [x(t, "string(.//p:EndToEndId)") for t in txs] == [r["id"] or "NOTPROVIDED" for r in rows])
        check("date and own account", x(None, "string(//p:ReqdExctnDt/p:Dt)") == str(day) and x(None, "string(//p:DbtrAcct//p:IBAN)") == OWN)
        check("instant", bool(x(None, "//p:LclInstrm")) == bool(i % 2))

        names = {"first": "FRST", "recurring": "RCUR", "final": "FNAL", "once": "OOFF", "": "RCUR"}
        for n, row in enumerate(rows):
            row.pop("reference")
            row.update(mandate=f"M-{n}", signed="2026-01-31", sequence=random.choice(list(names)))
        write(table, rows, random.choice(",;"))
        r = run("debit", table, "--name", "Jörg & Co", "--iban", OWN, "--creditor", "DE98ZZZ09999999999", "--date", day, "--output", out, "--force", *(["--b2b"] if i % 2 else []))
        check("debit", r.returncode == 0, r.stderr)
        x = parse(out, "pain.008.001.08")
        got = sorted((x(t, "string(.//p:MndtId)"), x(t, "string(p:DbtrAcct//p:IBAN)"), x(t, "string(p:InstdAmt)"), x(t, "string(../p:PmtTpInf/p:SeqTp)")) for t in x(None, "//p:DrctDbtTxInf"))
        check("debits", got == sorted((r["mandate"], r["iban"], r["amount"].replace(",", "."), names[r["sequence"]]) for r in rows))
        check("debit sum", x(None, "string(//p:GrpHdr/p:CtrlSum)") == total(rows))
        check("scheme", {e.text for e in x(None, "//p:LclInstrm/p:Cd")} == {"B2B" if i % 2 else "CORE"})

    ibans = []
    for _ in range(300):
        iban = german_iban()
        if random.random() < 0.5:
            at = random.randrange(2, 22)
            iban = iban[:at] + str(random.randrange(10)) + iban[at + 1:]
        ibans.append(iban)
    lines = run("check", *ibans).stdout.splitlines()
    check("IBANs", [line.endswith("  ok") for line in lines] == [mod97(i) for i in ibans])
    check("exit code of check", run("check", OWN).returncode == 0 and run("check", OWN, "DE00").returncode == 1)

    good = [{"name": "Ann", "iban": OWN, "amount": "1.00"}]
    args = ["--name", "Me", "--iban", OWN, "--date", day, "--output"]
    write(table, good)
    fresh = tmp / "fresh.xml"
    check("a new file", run("transfer", table, *args, fresh).returncode == 0)
    before = fresh.read_bytes()
    r = run("transfer", table, *args, fresh)
    check("no silent replacement", r.returncode == 2 and "--force" in r.stderr and fresh.read_bytes() == before, r.stderr)
    for name, rows, expected in [
        ("bad amount", [{**good[0], "amount": "1.234"}], "line 2"), ("bad IBAN", [good[0], {**good[0], "iban": "DE88370400440532013000"}], "payment 2 (Ann)"),
        ("unknown column", [{**good[0], "betrag": "1"}], "unknown column"), ("no name", [{**good[0], "name": ""}], "the name is missing"),
    ]:
        write(table, rows)
        r = run("transfer", table, *args, tmp / "never.xml")
        check(name, r.returncode == 2 and expected in r.stderr and not (tmp / "never.xml").exists(), r.stderr)
    r = run("transfer", tmp / "missing.csv", *args, tmp / "never.xml")
    check("missing table", r.returncode == 2 and "missing.csv" in r.stderr, r.stderr)

print(f"{passed} checks passed, {failed} failed")
sys.exit(1 if failed else 0)
