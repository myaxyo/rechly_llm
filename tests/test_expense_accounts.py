"""Every SKR03/SKR04 pair in the repo must be a real pair from DATEV's 2026 charts (Art.-Nr. 11174 and 11175)."""
import json
import re
from pathlib import Path

import pytest

from scripts.benchmark_comprehensive import __file__ as BENCHMARK
from scripts.dataset_generator_engine import EXPENSE_DEFINITIONS

ROOT = Path(__file__).resolve().parents[1]

OFFICIAL = {
    ("0480", "0670"): "Geringwertige Wirtschaftsgüter",
    ("2100", "7300"): "Zinsen und ähnliche Aufwendungen",
    ("3100", "5900"): "Fremdleistungen",
    ("3123", "5923"): "Sonstige Leistungen aus anderem EU-Land, 19 % Vorsteuer und Umsatzsteuer",
    ("4138", "6120"): "Beiträge zur Berufsgenossenschaft",
    ("4210", "6310"): "Miete (unbewegliche Wirtschaftsgüter)",
    ("4228", "6318"): "Miet- und Pachtnebenkosten",
    ("4230", "6320"): "Heizung",
    ("4240", "6325"): "Gas, Strom, Wasser",
    ("4250", "6330"): "Reinigung",
    ("4360", "6400"): "Versicherungen",
    ("4380", "6420"): "Beiträge",
    ("4520", "6520"): "Fahrzeug-Versicherungen",
    ("4530", "6530"): "Laufende Fahrzeug-Betriebskosten",
    ("4540", "6540"): "Fahrzeug-Reparaturen",
    ("4570", "6560"): "Mietleasing Kfz",
    ("4600", "6600"): "Werbekosten",
    ("4630", "6610"): "Geschenke abzugsfähig",
    ("4650", "6640"): "Bewirtungskosten",
    ("4673", "6673"): "Reisekosten Unternehmer Fahrtkosten",
    ("4674", "6674"): "Reisekosten Unternehmer Verpflegungsmehraufwand",
    ("4676", "6680"): "Reisekosten Unternehmer Übernachtungsaufwand",
    ("4801", "6450"): "Reparaturen und Instandhaltung von Bauten",
    ("4805", "6470"): "Reparaturen Betriebs- und Geschäftsausstattung",
    ("4910", "6800"): "Porto",
    ("4920", "6805"): "Telefon",
    ("4930", "6815"): "Bürobedarf",
    ("4940", "6820"): "Zeitschriften, Bücher",
    ("4945", "6821"): "Fortbildungskosten",
    ("4950", "6825"): "Rechts- und Beratungskosten",
    ("4955", "6830"): "Buchführungskosten",
    ("4957", "6827"): "Abschluss- und Prüfungskosten",
    ("4964", "6837"): "Zeitlich befristete Überlassung von Rechten (Lizenzen)",
    ("4970", "6855"): "Nebenkosten des Geldverkehrs",
    ("4980", "6850"): "Sonstiger Betriebsbedarf",
    ("4985", "6845"): "Werkzeuge und Kleingeräte",
}
PAIR = re.compile(r'skr03(?:_account)?\\*": \\*"(\d{4})\\*",(?:\\n|\s)*\\*"(?:expected_)?skr04(?:_account)?\\*": \\*"(\d{4})')
FILES = [
    "Modelfile", "Modelfile.0.5b", "Modelfile.1.5b", "data/seed_dataset.jsonl", "data/rechly_german_accounting.jsonl",
    "scripts/receipt_vision_ocr.py", "scripts/serve_api.py", "scripts/dataset_generator_engine.py", BENCHMARK,
]


@pytest.mark.parametrize("path", FILES)
def test_account_pairs_are_official(path):
    pairs = set(PAIR.findall((ROOT / path).read_text(encoding="utf-8")))
    assert pairs, f"no account pairs found in {path}"
    assert pairs <= set(OFFICIAL), pairs - set(OFFICIAL)


def test_preferred_answers_use_official_pairs():
    """Rejected answers may be wrong on purpose, chosen ones may not."""
    rows = [json.loads(line) for line in (ROOT / "data/rechly_preference_pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    pairs = {p for r in rows for p in PAIR.findall(json.dumps(r["chosen"], ensure_ascii=False))}
    assert pairs and pairs <= set(OFFICIAL), pairs - set(OFFICIAL)


def test_known_mistakes_stay_fixed():
    accounts = {text: (d["skr03"], d["skr04"]) for d in EXPENSE_DEFINITIONS for text in d["inputs"]}
    expected = {"Kontoführungsgebühren": ("4970", "6855"), "Stromrechnung": ("4240", "6325"), "Heizkosten": ("4230", "6320"),
                "Leasingrate Firmenwagen BMW": ("4570", "6560"), "Verpflegungsmehraufwand 2-tägige": ("4674", "6674"),
                "Hotelübernachtung": ("4676", "6680"), "Akkuschrauber": ("4985", "6845"), "Fachseminar": ("4945", "6821")}
    for key, pair in expected.items():
        assert [p for t, p in accounts.items() if key in t] == [pair], key
