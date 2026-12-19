#!/usr/bin/env python3
"""Round 4 data: more confirm-before-write dialogues, no SKR/DATEV account guessing.

Round 3b started to say "Erledigt" after the user's "Ja" without calling the tool. This adds
many status-change dialogues (yes, no, failed write) and a separate test split whose user
phrasings never appear in training. SKR and DATEV records are left out: the repo's account
table has wrong numbers, and account lookup belongs in code.
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rechly_dataset import SYSTEM, de_money, fake_invoices, tc, tool_result  # noqa: E402
from rechly_tools import RECHLY_TOOLS  # noqa: E402

DROP = {"legacy_5_skr_expenses", "legacy_8_datev_buchungssatz"}
YES = ["Ja", "ja bitte", "Ja, mach", "Ja, bitte ändern", "Jo", "Ja genau", "Bestätigt", "Ja, ist richtig", "ok ja", "Ja, stimmt"]
NO = ["Nein", "Nein, doch nicht", "Lieber nicht", "nee", "Abbrechen", "Nein, falsche Rechnung"]
YES_TEST = ["Passt, mach das bitte", "Ja, kannst du so machen", "Einverstanden", "ja klar", "Genau, bitte umstellen"]
NO_TEST = ["Stopp, nicht ändern", "Nein, lass es so", "Ach nein, warte", "Bitte nicht"]


def dialogue(rng, kind, yes, no):
    """kind: yes (next turn is the confirmed call), done, failed, no."""
    inv = fake_invoices(rng, 1, "sent")[0]
    new = rng.choice(["paid", "paid", "cancelled", "sent"])
    word = {"paid": "bezahlt", "cancelled": "storniert", "sent": "versendet"}[new]
    if new == "sent":
        inv["status"] = "draft"
    nr = inv["invoice_number"]
    others = fake_invoices(rng, rng.randrange(1, 4)) + [inv]
    rng.shuffle(others)
    msgs = [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": rng.choice([f"Markiere {nr} als {word}", f"{nr} ist {word}", f"Setz die Rechnung {nr} auf {word}",
                                                    f"Kannst du {nr} als {word} eintragen?"])},
            tc("list_invoices", limit=50), tool_result(others),
            tc("set_invoice_status", invoice_id=inv["id"], status=new),
            tool_result({"applied": False, "invoice_number": nr, "total_gross": inv["total_gross"], "from": inv["status"], "to": new}),
            {"role": "assistant", "content": f"Soll ich die Rechnung {nr} über {de_money(inv['total_gross'])} EUR wirklich als {word} markieren? Bitte bestätige mit Ja."}]
    if kind == "no":
        return msgs + [{"role": "user", "content": rng.choice(no)},
                       {"role": "assistant", "content": f"In Ordnung, die Rechnung {nr} bleibt unverändert."}]
    msgs += [{"role": "user", "content": rng.choice(yes)}, tc("set_invoice_status", invoice_id=inv["id"], status=new, confirm=True)]
    if kind == "done":
        msgs += [tool_result({"applied": True, "invoice_number": nr, "status": new}),
                 {"role": "assistant", "content": f"Erledigt: {nr} ist jetzt als {word} markiert."}]
    elif kind == "failed":
        msgs += [tool_result({"error": rng.choice(["Invoice not found", "Status change not allowed", "Internal error"])}),
                 {"role": "assistant", "content": f"Das hat nicht geklappt: Die Rechnung {nr} wurde nicht geändert. Bitte prüfe sie in Rechly und versuche es noch einmal."}]
    return msgs


def status_records(seed, counts, yes, no):
    rng = random.Random(seed)
    return [{"messages": dialogue(rng, k, yes, no), "tools": RECHLY_TOOLS} for k, n in counts.items() for _ in range(n)]


def read(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def tasks_of(path):
    return [r["task"] for r in read(path.with_name(path.stem + ".tasks.jsonl"))]


def kept(path):
    return [(r, t) for r, t in zip(read(path), tasks_of(path)) if t not in DROP]


def write(path, rows):
    path.write_text("".join(json.dumps({k: v for k, v in r.items() if k in ("messages", "tools")}, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=Path, default=Path("data/generated/rechly_v2"))
    ap.add_argument("--general", type=Path, default=Path("data/generated/general"))
    ap.add_argument("--out", type=Path, default=Path("data/generated/rechly_v4"))
    args = ap.parse_args()
    rng = random.Random(4)
    args.out.mkdir(parents=True, exist_ok=True)

    train = [r for r, _ in rng.sample(kept(args.tasks / "train.jsonl"), 750)]
    general = rng.sample(read(args.general / "train.jsonl"), 200)
    status = status_records(41, {"yes": 140, "done": 35, "failed": 30, "no": 45}, YES, NO)
    rows = train + general + status
    rng.shuffle(rows)
    write(args.out / "train.jsonl", rows)

    valid = [r for r, _ in kept(args.tasks / "valid.jsonl")][:80] + read(args.general / "valid.jsonl")
    write(args.out / "valid.jsonl", valid + status_records(42, {"yes": 12, "no": 6}, YES, NO))

    test = kept(args.tasks / "test.jsonl")
    write(args.out / "test.jsonl", [r for r, _ in test])
    (args.out / "test.tasks.jsonl").write_text("".join(json.dumps({"task": t}) + "\n" for _, t in test))
    confirm = status_records(43, {"yes": 40, "no": 20, "failed": 15}, YES_TEST, NO_TEST)
    write(args.out / "confirm.jsonl", confirm)
    (args.out / "confirm.tasks.jsonl").write_text('{"task": "tools"}\n' * len(confirm))
    print(json.dumps({"train": len(rows), "test": len(test), "confirm_test": len(confirm)}))


if __name__ == "__main__":
    main()
