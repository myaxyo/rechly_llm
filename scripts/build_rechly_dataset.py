#!/usr/bin/env python3
"""Build the Rechly v2 training set: the exact prompts Rechly web and desktop send.

Every answer is derived from facts in its own prompt, so the model learns to copy names,
amounts and dates instead of inventing them. Sources:

* app tasks: the prompt builders in rechly_web (api/ai/invoice-assistant) and
  rechly_desktop (src/ai.ts parseWithOllama), ported 1:1
* Rechly help guides (data/sources/rechly_help_guides.json, extracted from rechly_web)
* Rechly MCP tools (scripts/rechly_tools.py) for multi-step tool calling
* reviewed legacy domains from data/rechly_german_accounting.jsonl

Usage:
    python scripts/build_rechly_dataset.py --out data/generated/rechly_v2
"""
import argparse
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rechly_tools import RECHLY_TOOLS  # noqa: E402
from validate_dataset import identify_domain  # noqa: E402

SYSTEM = ("Du bist Rechly KI, der lokale Assistent der Rechnungssoftware Rechly (Web und Desktop). "
          "Antworte auf Deutsch, präzise und genau im verlangten Format. Erfinde keine Angaben: "
          "Was in der Eingabe fehlt, bleibt leer (null) oder wird nachgefragt.")

# ─── Fictitious data pools ────────────────────────────────────────────────────

SURNAMES = ["Müller", "Schmidt", "Schneider", "Fischer", "Weber", "Meyer", "Wagner", "Becker", "Schulz", "Hoffmann",
            "Koch", "Richter", "Klein", "Wolf", "Schröder", "Neumann", "Schwarz", "Braun", "Zimmermann", "Krüger",
            "Hartmann", "Lange", "Werner", "Krause", "Lehmann", "Köhler", "Maier", "Huber", "Kaiser", "Fuchs",
            "Peters", "Lang", "Scholz", "Möller", "Weiß", "Jung", "Hahn", "Vogel", "Friedrich", "Keller",
            "Günther", "Frank", "Berger", "Winkler", "Roth", "Beck", "Lorenz", "Baumann", "Franke", "Albrecht",
            "Yilmaz", "Nowak", "Kowalski", "Demir", "Popescu", "Rossi", "Haas", "Brandt", "Engel", "Arnold"]
FIRSTNAMES = ["Anna", "Thomas", "Julia", "Michael", "Sarah", "Stefan", "Laura", "Andreas", "Lisa", "Markus",
              "Katharina", "Daniel", "Sophie", "Jan", "Lea", "Tobias", "Miriam", "Florian", "Nina", "Sebastian",
              "Elif", "Mehmet", "Olga", "Piotr", "Hannah", "Lukas", "Emma", "Felix", "Clara", "Jonas"]
TRADES = ["Bau", "Elektro", "IT-Service", "Design", "Consulting", "Gartenbau", "Immobilien", "Logistik", "Medien",
          "Haustechnik", "Software", "Event", "Reinigung", "Autohaus", "Metallbau", "Holzbau", "Druckerei",
          "Marketing", "Sanitär", "Dachdeckerei", "Malerbetrieb", "Fotostudio", "Spedition", "Tischlerei"]
FORMS = ["GmbH", "GmbH", "GmbH", "UG (haftungsbeschränkt)", "e.K.", "KG", "OHG", "GmbH & Co. KG", "AG", "GbR"]
INSTITUTIONS = ["Kanzlei {s} & Partner", "Praxis Dr. {s}", "Café {s}", "Hotel {s}hof", "Bäckerei {s}",
                "Architekturbüro {s}", "Steuerbüro {s}", "Zahnarztpraxis Dr. {s}", "Fahrschule {s}", "Weingut {s}"]
CITIES = [("Berlin", "10115"), ("Hamburg", "20095"), ("München", "80331"), ("Köln", "50667"), ("Frankfurt am Main", "60311"),
          ("Stuttgart", "70173"), ("Düsseldorf", "40213"), ("Leipzig", "04109"), ("Dortmund", "44135"), ("Essen", "45127"),
          ("Bremen", "28195"), ("Dresden", "01067"), ("Hannover", "30159"), ("Nürnberg", "90402"), ("Duisburg", "47051"),
          ("Bochum", "44787"), ("Wuppertal", "42103"), ("Bielefeld", "33602"), ("Bonn", "53111"), ("Münster", "48143"),
          ("Mannheim", "68159"), ("Karlsruhe", "76133"), ("Augsburg", "86150"), ("Wiesbaden", "65183"), ("Kiel", "24103"),
          ("Freiburg im Breisgau", "79098"), ("Rostock", "18055"), ("Kassel", "34117"), ("Erfurt", "99084"), ("Regensburg", "93047")]
STREETS = ["Hauptstraße", "Bahnhofstraße", "Gartenstraße", "Schulstraße", "Dorfstraße", "Lindenstraße", "Bergstraße",
           "Kirchstraße", "Waldstraße", "Ringstraße", "Mühlenweg", "Am Markt", "Industriestraße", "Hafenstraße", "Rosenweg"]
OWN_COMPANIES = ["Webagentur Nord", "Malerbetrieb Sommer", "IT-Beratung Krämer", "Fotografie Lichtblick", "Elektro Funke",
                 "Gartenpflege Grünzeit", "Übersetzungsbüro Wortwahl", "Schreinerei Holzwerk", "Coaching Klarsicht",
                 "Reinigungsservice Glanz", "Grafikdesign Pixelwerk", "Umzüge Schnell", "Sanitär Wasserfall", "Tontechnik Hall"]

# key: (raw phrasings, formal description, unit, price range, reduced VAT?)
SERVICES = [
    (["Beratung", "beratung", "IT-Beratung", "consulting"], "IT-Beratung", "Stunde", (60, 160), False),
    (["Webdesign", "webdesign", "Website-Gestaltung"], "Webdesign und Gestaltung der Website", "Stunde", (55, 120), False),
    (["Programmierung", "programmierung", "Entwicklung", "coding"], "Softwareentwicklung", "Stunde", (70, 140), False),
    (["Wartung Server", "Serverwartung", "server gewartet"], "Wartung und Pflege des Servers", "Stunde", (60, 130), False),
    (["SEO", "SEO-Optimierung", "seo optimierung"], "Suchmaschinenoptimierung (SEO)", "Stunde", (60, 120), False),
    (["Logo-Design", "Logo entworfen", "logo"], "Entwurf eines Logos", "Pauschal", (250, 1500), False),
    (["Hosting", "Webhosting", "hosting"], "Webhosting", "Monat", (8, 60), False),
    (["Montage", "Montagestunden", "montage"], "Montagearbeiten", "Stunde", (45, 95), False),
    (["Elektroinstallation", "elektro", "Elektroarbeiten"], "Elektroinstallationsarbeiten", "Stunde", (50, 95), False),
    (["Malerarbeiten", "streichen", "Wände gestrichen"], "Malerarbeiten", "Stunde", (40, 75), False),
    (["Fliesenlegen", "fliesen", "Fliesenarbeiten"], "Fliesenlegearbeiten", "Stunde", (45, 85), False),
    (["Anfahrt", "Anfahrtspauschale", "anfahrt"], "Anfahrtspauschale", "Pauschal", (25, 90), False),
    (["Material", "Materialkosten", "Kleinmaterial"], "Material", "Pauschal", (20, 600), False),
    (["Gartenpflege", "rasen mähen", "Grünschnitt"], "Gartenpflege", "Stunde", (35, 65), False),
    (["Fotoshooting", "Fotografie", "Shooting"], "Fotoshooting", "Stunde", (80, 250), False),
    (["Bildbearbeitung", "Retusche", "bilder bearbeitet"], "Bildbearbeitung", "Stück", (5, 40), False),
    (["Übersetzung", "übersetzung", "Übersetzung DE-EN"], "Fachübersetzung Deutsch-Englisch", "Stunde", (45, 90), False),
    (["Coaching", "coaching session", "Einzelcoaching"], "Coaching-Sitzung", "Stunde", (90, 220), False),
    (["Workshop", "Schulung", "workshop"], "Workshop", "Tag", (600, 2200), False),
    (["Reinigung", "Büroreinigung", "putzen"], "Büroreinigung", "Stunde", (25, 45), False),
    (["Umzugshilfe", "umzug", "Umzugsservice"], "Umzugsdienstleistung", "Stunde", (35, 70), False),
    (["Transport", "Lieferung", "transport"], "Transport", "Pauschal", (40, 400), False),
    (["Texterstellung", "Texte geschrieben", "Copywriting"], "Texterstellung", "Stunde", (50, 110), False),
    (["Social Media Betreuung", "social media", "Instagram-Betreuung"], "Social-Media-Betreuung", "Monat", (300, 1500), False),
    (["Buchhaltung", "buchhaltung", "Belege gebucht"], "Buchhaltungsleistungen", "Stunde", (40, 90), False),
    (["Projektmanagement", "PM", "projektleitung"], "Projektmanagement", "Tag", (550, 1100), False),
    (["Lizenz", "Softwarelizenz", "lizenz"], "Softwarelizenz", "Stück", (20, 900), False),
    (["Druck Flyer", "Flyer drucken", "flyer"], "Druck von Flyern", "Stück", (1, 3), False),
    (["Tischlerarbeiten", "Schreinerarbeiten", "tischler"], "Tischlerarbeiten", "Stunde", (45, 85), False),
    (["Heizungswartung", "heizung gewartet", "Wartung Heizung"], "Wartung der Heizungsanlage", "Pauschal", (120, 350), False),
    (["Fachbuch", "Buch", "Fachliteratur"], "Fachbuch", "Stück", (20, 90), True),
    (["Catering", "Lebensmittel", "Brötchenplatte"], "Lebensmittellieferung", "Stück", (8, 60), True),
    (["Tontechnik", "Ton-Betreuung", "tontechnik"], "Tontechnische Betreuung", "Stunde", (45, 95), False),
    (["Video-Schnitt", "videoschnitt", "Schnitt"], "Videoschnitt", "Stunde", (50, 110), False),
    (["Support", "Fernwartung", "support"], "IT-Support per Fernwartung", "Stunde", (45, 110), False),
]

UNIT_TOKENS = {
    "Stunde": ["Std.", "Stunden", "h", "Std"],
    "Tag": ["Tage", "Tag", "PT"],
    "Stück": ["x", "Stück", "Stk."],
    "Monat": ["Monate", "Monat"],
    "Pauschal": ["pauschal"],
}


def rid(rng, n=20):
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


def company(rng):
    kind = rng.random()
    s = rng.choice(SURNAMES)
    if kind < 0.55:
        return f"{s} {rng.choice(TRADES)} {rng.choice(FORMS)}"
    if kind < 0.8:
        return rng.choice(INSTITUTIONS).format(s=s)
    return f"{rng.choice(FIRSTNAMES)} {s}"


def de_money(x):
    s = f"{x:,.2f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def price_text(rng, p):
    """How a user might type a price."""
    if p == int(p):
        p_int = int(p)
        style = rng.random()
        if style < 0.35:
            return f"{p_int}€"
        if style < 0.55:
            return f"{p_int} €"
        if style < 0.7:
            return f"{p_int},00 €"
        if style < 0.85:
            return f"{p_int} EUR" if p_int < 1000 else f"{de_money(p)} EUR"
        return f"{p_int} Euro"
    style = rng.random()
    if style < 0.6:
        return f"{de_money(p)} €"
    if style < 0.8:
        return f"{de_money(p)}€"
    return f"{p:.2f} EUR"


def pick_price(rng, lo, hi):
    p = rng.uniform(lo, hi)
    r = rng.random()
    if r < 0.6:
        return float(round(p / 5) * 5 or 5)
    if r < 0.85:
        return float(round(p))
    return round(p, 2)


def qty_for(rng, unit):
    if unit == "Pauschal":
        return 1
    if unit == "Stunde":
        return rng.choice([1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 40])
    if unit == "Tag":
        return rng.choice([1, 2, 3, 5, 10])
    if unit == "Monat":
        return rng.choice([1, 3, 6, 12])
    return rng.choice([1, 2, 3, 5, 10, 25, 50, 100, 250, 500])


def qty_text(q):
    return str(q).replace(".", ",") if q != int(q) else str(int(q))


def item_text(rng, raw, unit, q, p):
    pt = price_text(rng, p)
    qt = qty_text(q)
    if unit == "Pauschal":
        return rng.choice([f"{raw} pauschal {pt}", f"{raw} {pt} pauschal", f"Pauschale {raw} {pt}", f"{raw} {pt}"])
    if q == 1 and rng.random() < 0.3:
        return f"{raw} {pt}"
    tok = rng.choice(UNIT_TOKENS[unit])
    sep = rng.choice(["à", "à", "zu je", "je", "a", "für je", "@"])
    if tok == "x":
        return rng.choice([f"{qt}x {raw} {sep} {pt}", f"{qt} x {raw} {sep} {pt}"])
    return rng.choice([f"{qt} {tok} {raw} {sep} {pt}", f"{raw}: {qt} {tok} {sep} {pt}"])


def make_order(rng, small_business=False, farming=False, n_items=None):
    n_items = n_items or rng.choices([1, 2, 3, 4], [45, 35, 15, 5])[0]
    services = rng.sample(SERVICES, n_items)
    items = []
    default_vat = 0 if small_business else (7.8 if farming else 19)
    for raws, formal, unit, (lo, hi), reduced in services:
        q = qty_for(rng, unit)
        p = pick_price(rng, lo, hi)
        raw = rng.choice(raws)
        vat = default_vat
        if reduced and not small_business and not farming:
            vat = 7
        items.append({"raw": raw, "formal": formal, "unit": unit, "q": q, "p": p, "vat": vat,
                      "text": item_text(rng, raw, unit, q, p)})
    return items


def payment_clause(rng):
    """Return (text in prompt or '', due_days or None, skonto tuple or None, immediate)."""
    r = rng.random()
    if r < 0.3:
        return "", None, None, False
    if r < 0.38:
        return rng.choice(["sofort fällig", "zahlbar sofort", "sofort zahlbar ohne Abzug"]), 0, None, True
    days = rng.choice([7, 10, 14, 14, 14, 21, 30, 30, 45, 60])
    base = rng.choice([f"zahlbar in {days} Tagen", f"Zahlungsziel {days} Tage", f"innerhalb von {days} Tagen",
                       f"fällig in {days} Tagen", f"Zahlungsziel: {days} Tage netto"])
    if rng.random() < 0.3:
        pct = rng.choice([2, 2, 3, 1.5])
        sk_days = rng.choice([d for d in (5, 7, 10, 14) if d < days] or [5])
        pct_t = qty_text(pct)
        sk = rng.choice([f"{pct_t}% Skonto bei Zahlung innerhalb von {sk_days} Tagen",
                         f"{pct_t} % Skonto binnen {sk_days} Tagen", f"bei Zahlung in {sk_days} Tagen {pct_t}% Skonto"])
        return f"{base}, {sk}", days, (pct, sk_days), False
    return base, days, None, False


def terms_text(due_days, skonto, immediate):
    if immediate:
        return "Zahlbar sofort ohne Abzug."
    if due_days is None:
        return None
    if skonto:
        pct, sk_days = skonto
        return (f"Zahlbar innerhalb von {due_days} Tagen ohne Abzug. Bei Zahlung innerhalb von {sk_days} Tagen "
                f"gewähren wir {qty_text(pct)} % Skonto.")
    return f"Zahlbar innerhalb von {due_days} Tagen ohne Abzug."


def client_list(rng, target, n):
    """Known clients; returns (list, matched entry or None, how the user names the client)."""
    others = set()
    while len(others) < n:
        c = company(rng)
        if c != target:
            others.add(c)
    clients = [{"id": rid(rng), "name": c} for c in others]
    mode = rng.random()
    if mode < 0.45 and n > 0:
        entry = {"id": rid(rng), "name": target}
        clients.insert(rng.randrange(len(clients) + 1), entry)
        spoken = target
        words = target.split()
        if len(words) > 2 and rng.random() < 0.4 and words[0] not in {"Praxis", "Kanzlei", "Café", "Hotel"}:
            # User types a shorter form, e.g. "Müller Bau" for "Müller Bau GmbH"
            short = " ".join(words[:2])
            if sum(short.casefold() in c["name"].casefold() for c in clients) == 1:
                spoken = short
        return clients, entry, spoken
    return clients, None, target


def invoice_request_text(rng, client_spoken, items, pay_text, extras=""):
    item_str_sep = rng.choice([", ", " und ", "; ", " + "])
    if len(items) > 1 and rng.random() < 0.2:
        body = "\n".join(f"- {it['text']}" for it in items)
        head = rng.choice([f"Rechnung an {client_spoken}:", f"Kunde: {client_spoken}", f"Rechnung für {client_spoken}"])
        tail = f"\n{pay_text[0].upper() + pay_text[1:]}" if pay_text else ""
        return f"{head}\n{body}{tail}{extras}"
    body = item_str_sep.join(it["text"] for it in items)
    templates = [
        "Rechnung an {c}: {b}{p}", "Rechnung an {c} – {b}{p}", "Erstelle eine Rechnung für {c}: {b}{p}",
        "mach mal ne rechnung für {c}, {b}{p}", "{c}: {b}{p}", "Bitte Rechnung an {c} über {b}{p}",
        "Neue Rechnung {c}. Positionen: {b}{p}", "Für {c} abrechnen: {b}{p}", "{b} für {c}{p}",
        "Kunde {c}, {b}{p}",
    ]
    p = f", {pay_text}" if pay_text else ""
    return rng.choice(templates).format(c=client_spoken, b=body, p=p) + extras


def draft_json(client, client_name, due_days, terms, items, with_notes, note):
    out = {"client_id": client["id"] if client else None, "client_name": client_name, "due_days": due_days,
           "payment_terms": terms}
    if with_notes:
        out["notes"] = note
    out["items"] = [{"description": it["formal"], "quantity": it["q"], "unit_of_measure": it["unit"],
                     "price": it["p"], "tax_rate_percent": it["vat"]} for it in items]
    return json.dumps(out, ensure_ascii=False)


NOTES = ["Vielen Dank für Ihren Auftrag.", "Vielen Dank für die gute Zusammenarbeit.",
         "Wir bedanken uns für Ihren Auftrag und freuen uns auf die weitere Zusammenarbeit.",
         "Vielen Dank für Ihr Vertrauen."]


def task_parse_web(rng):
    small = rng.random() < 0.2
    farming = not small and rng.random() < 0.05
    items = make_order(rng, small, farming)
    target = company(rng)
    n_known = rng.choice([0, 0, 2, 3, 5, 8, 12])
    clients, entry, spoken = client_list(rng, target, n_known)
    pay_text, due_days, skonto, immediate = payment_clause(rng)
    extras = ""
    if small and rng.random() < 0.3:
        extras = rng.choice([" (Kleinunternehmer)", ". Ich bin Kleinunternehmer.", ", ohne MwSt da Kleinunternehmer"])
    text = invoice_request_text(rng, spoken, items, pay_text, extras)
    default_vat = 0 if small else (7.8 if farming else 19)
    vat_t = qty_text(default_vat)
    client_lines = "\n".join(f'- ID: "{c["id"]}", Name: "{c["name"]}"' for c in clients[:50])
    parts = [
        "Du bist ein präziser deutscher Buchhaltungs-KI-Assistent. Extrahiere aus dem folgenden Freitext einen strukturierten Rechnungsentwurf.",
        "Gib AUSSCHLIESSLICH valides JSON ohne Markdown-Codeblöcke und ohne Erklärungen zurück.",
        f"Bekannte Kunden:\n{client_lines}" if client_lines else "",
        f"Standard-Umsatzsteuersatz: {vat_t}%",
        f'Freitext-Eingabe: "{text}"',
        "Erwartetes JSON-Schema:\n{\n  \"client_id\": \"Exakte ID aus Bekannte Kunden falls passend, sonst null\",\n"
        "  \"client_name\": \"Erkannter Kundenname oder null\",\n  \"due_days\": 14,\n"
        "  \"payment_terms\": \"Formulierte Zahlungsbedingungen falls erwähnt, sonst null\",\n"
        "  \"notes\": \"Kurze freundliche Rechnungsnotiz passend zum Auftrag oder null\",\n  \"items\": [\n    {\n"
        "      \"description\": \"Professionell formulierte Leistungsbeschreibung auf Deutsch\",\n      \"quantity\": 1,\n"
        "      \"unit_of_measure\": \"Stunde | Stück | Tag | Monat | Pauschal\",\n      \"price\": 100.0,\n"
        f"      \"tax_rate_percent\": {vat_t}\n    }}\n  ]\n}}",
    ]
    prompt = "\n\n".join(p for p in parts if p)
    note = "Gemäß § 19 UStG wird keine Umsatzsteuer berechnet (Kleinunternehmerregelung)." if small else rng.choice(NOTES)
    name = entry["name"] if entry else spoken
    return prompt, draft_json(entry, name, due_days, terms_text(due_days, skonto, immediate), items, True, note)


def task_parse_desktop(rng):
    small = rng.random() < 0.2
    items = [it for it in make_order(rng, small) if it["unit"] != "Monat"] or make_order(rng, small, n_items=1)
    for it in items:
        if it["unit"] == "Monat":
            it["unit"] = "Stück"
    target = company(rng)
    clients, entry, spoken = client_list(rng, target, rng.choice([0, 2, 4, 6, 10]))
    pay_text, due_days, skonto, immediate = payment_clause(rng)
    text = invoice_request_text(rng, spoken, items, pay_text)
    client_lines = "\n".join(f'- ID: "{c["id"]}", Name: "{c["name"]}"' for c in clients[:25])
    vat = 0 if small else 19
    prompt = f"""Du bist der Rechly KI-Rechnungsassistent für Deutschland.
Extrahiere aus folgendem Satz einen Rechnungsentwurf im exakten JSON-Format:
Eingabe: "{text}"
Bekannte Kunden:
{client_lines}

Antworte AUSSCHLIESSLICH mit einem validen JSON-Objekt ohne Erklärungen oder Markdown-Backticks:
{{
  "client_id": "Passende ID oder null",
  "client_name": "Erkannter Name oder null",
  "due_days": 14,
  "payment_terms": "Zahlungsbedingungen oder null",
  "items": [
    {{
      "description": "Präzise deutsche Leistungsbezeichnung",
      "quantity": 1,
      "unit_of_measure": "Stunde | Stück | Tag | Pauschal",
      "price": 100,
      "tax_rate_percent": {vat}
    }}
  ]
}}"""
    name = entry["name"] if entry else spoken
    return prompt, draft_json(entry, name, due_days, terms_text(due_days, skonto, immediate), items, False, None)


# ─── Web text actions (port of buildPrompt in invoice-assistant/route.ts) ─────

def iso(d):
    return d.isoformat()


def de_date(d):
    return d.strftime("%d.%m.%Y")


def invoice_ctx(rng):
    issue = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 360))
    due = issue + timedelta(days=rng.choice([7, 14, 14, 30]))
    items = make_order(rng)
    net = sum(it["q"] * it["p"] for it in items)
    gross = round(sum(it["q"] * it["p"] * (1 + it["vat"] / 100) for it in items), 2)
    num = f"RE-{issue.year}-{rng.randrange(1, 999):03d}" if rng.random() < 0.8 else f"{issue.year}{rng.randrange(1, 9999):04d}"
    return {"company": rng.choice(OWN_COMPANIES), "client": company(rng), "number": num, "issue": issue, "due": due,
            "items": items, "net": net, "gross": gross,
            "email": rng.choice(["", f"buchhaltung@{rid(rng, 6)}.example"])}


def base_lines(c, with_items=False):
    lines = [f"Unternehmen: {c['company']}", f"Kunde: {c['client']}", f"Rechnungsnummer: {c['number']}",
             f"Rechnungsdatum: {iso(c['issue'])}", f"Fälligkeitsdatum: {iso(c['due'])}",
             f"Gesamtbetrag: {c['gross']:.2f} EUR"]
    if with_items:
        lines.append("Positionen:\n" + "\n".join(
            f"- {it['formal']}: {qty_text(it['q'])} {it['unit']} zu {it['p']:.2f} EUR" for it in c["items"]))
    return lines


def task_invoice_note(rng):
    c = invoice_ctx(rng)
    prompt = "\n\n".join(["Schreibe kurze professionelle Rechnungsnotizen auf Deutsch.",
                          "Die Antwort soll direkt einsetzbar sein und keine Einleitung enthalten."]
                         + base_lines(c, with_items=True) + ["Erzeuge 3 bis 5 Sätze, freundlich und sachlich."])
    first = rng.choice([f"Vielen Dank für Ihren Auftrag und das entgegengebrachte Vertrauen.",
                        f"Herzlichen Dank für die angenehme Zusammenarbeit.",
                        f"Wir bedanken uns für Ihren Auftrag."])
    sub = "die erbrachten Leistungen" if len(c["items"]) > 1 else f"die Leistung „{c['items'][0]['formal']}“"
    s2 = rng.choice([f"Mit dieser Rechnung {c['number']} stellen wir Ihnen {sub} in Rechnung.",
                     f"Hiermit berechnen wir Ihnen {sub} gemäß den aufgeführten Positionen."])
    s3 = rng.choice([f"Bitte überweisen Sie den Gesamtbetrag von {de_money(c['gross'])} EUR bis zum {de_date(c['due'])}.",
                     f"Wir bitten um Ausgleich des Gesamtbetrags von {de_money(c['gross'])} EUR bis spätestens {de_date(c['due'])}."])
    s4 = rng.choice([f"Geben Sie bei der Zahlung bitte die Rechnungsnummer {c['number']} als Verwendungszweck an.",
                     f"Bitte nennen Sie als Verwendungszweck die Rechnungsnummer {c['number']}."])
    s5 = rng.choice(["Bei Fragen zur Rechnung stehen wir Ihnen gerne zur Verfügung.",
                     "Für Rückfragen sind wir jederzeit gerne für Sie da.", ""])
    return prompt, " ".join(s for s in [first, s2, s3, s4, s5] if s)


def task_payment_terms(rng):
    c = invoice_ctx(rng)
    notes = rng.choice(["", "", "2% Skonto bei Zahlung innerhalb von 7 Tagen", "Teilzahlung vereinbart: 50% sofort",
                        "Bitte auf das Geschäftskonto überweisen"])
    prompt = "\n\n".join(["Formuliere professionelle Zahlungsbedingungen auf Deutsch für eine Rechnung.",
                          "Die Antwort soll direkt einsetzbar sein und keine Aufzählung enthalten, außer wenn es klar sinnvoll ist."]
                         + base_lines(c) + ([f"Kontextnotizen: {notes}"] if notes else []) +
                         ["Schreibe einen kurzen Absatz mit Zahlungsziel, Verwendungszweck und höflichem Hinweis auf fristgerechte Zahlung."])
    out = [rng.choice([f"Bitte überweisen Sie den Rechnungsbetrag von {de_money(c['gross'])} EUR bis zum {de_date(c['due'])} ohne Abzug.",
                       f"Der Rechnungsbetrag von {de_money(c['gross'])} EUR ist bis zum {de_date(c['due'])} ohne Abzug zahlbar."])]
    if "Teilzahlung" in notes:
        out = [f"Der Rechnungsbetrag beträgt {de_money(c['gross'])} EUR."]
    if "Skonto" in notes:
        out.append(f"Bei Zahlung innerhalb von 7 Tagen ab Rechnungsdatum dürfen Sie 2 % Skonto abziehen ({de_money(round(c['gross'] * 0.98, 2))} EUR).")
    elif "Teilzahlung" in notes:
        out.append(f"Wie vereinbart sind 50 % des Betrags ({de_money(round(c['gross'] / 2, 2))} EUR) sofort fällig, der Rest bis zum {de_date(c['due'])}.")
    elif "Geschäftskonto" in notes:
        out.append("Bitte nutzen Sie für die Überweisung unser auf der Rechnung angegebenes Geschäftskonto.")
    out.append(f"Bitte geben Sie als Verwendungszweck die Rechnungsnummer {c['number']} an.")
    out.append(rng.choice(["Vielen Dank für Ihre fristgerechte Zahlung.", "Wir danken Ihnen für die pünktliche Begleichung.",
                           "Für Ihre termingerechte Zahlung bedanken wir uns im Voraus."]))
    return prompt, " ".join(out)


def task_payment_reminder(rng):
    c = invoice_ctx(rng)
    pt = rng.choice(["", f"Zahlbar innerhalb von {(c['due'] - c['issue']).days} Tagen ohne Abzug."])
    notes = rng.choice(["", "", "Kunde hat bisher immer pünktlich gezahlt", "zweite Erinnerung"])
    prompt = "\n\n".join(["Entwirf eine professionelle Zahlungserinnerung auf Deutsch als E-Mail.",
                          "Struktur: zuerst eine Betreffzeile in der Form 'Betreff: ...', dann eine Leerzeile, dann der E-Mail-Text.",
                          f"Unternehmen: {c['company']}", f"Kunde: {c['client']}",
                          f"Kunden-E-Mail: {c['email'] or 'Nicht hinterlegt'}"] + base_lines(c)[2:] +
                         ([f"Bisherige Zahlungsbedingungen: {pt}"] if pt else []) + ([f"Notizen: {notes}"] if notes else []) +
                         ["Ton: freundlich, bestimmt, professionell. Keine rechtliche Drohung und keine Markdown-Formatierung."])
    second = notes == "zweite Erinnerung"
    subj = f"Betreff: {'Zweite ' if second else ''}Zahlungserinnerung zur Rechnung {c['number']}"
    greet = rng.choice(["Sehr geehrte Damen und Herren,", "Guten Tag,"])
    if c["client"].split()[0] in FIRSTNAMES:
        greet = rng.choice([f"Guten Tag {c['client']},", "Sehr geehrte Damen und Herren,"])
    p1 = (f"sicher ist es Ihrer Aufmerksamkeit entgangen: Für unsere Rechnung {c['number']} vom {de_date(c['issue'])} "
          f"über {de_money(c['gross'])} EUR konnten wir bis zum Fälligkeitsdatum {de_date(c['due'])} noch keinen Zahlungseingang feststellen.")
    if second:
        p1 = (f"leider ist unsere Rechnung {c['number']} vom {de_date(c['issue'])} über {de_money(c['gross'])} EUR trotz unserer ersten "
              f"Erinnerung weiterhin offen. Sie war am {de_date(c['due'])} fällig.")
    elif notes.startswith("Kunde hat bisher"):
        p1 = (f"da Sie Ihre Rechnungen bisher stets pünktlich beglichen haben, handelt es sich sicher nur um ein Versehen: "
              f"Unsere Rechnung {c['number']} vom {de_date(c['issue'])} über {de_money(c['gross'])} EUR war am {de_date(c['due'])} fällig "
              f"und ist bei uns noch als offen vermerkt.")
    p2 = rng.choice([f"Wir bitten Sie, den offenen Betrag in den nächsten Tagen unter Angabe der Rechnungsnummer {c['number']} zu überweisen.",
                     f"Bitte überweisen Sie den Betrag zeitnah und geben Sie dabei die Rechnungsnummer {c['number']} an."])
    p3 = "Sollte sich Ihre Zahlung mit dieser Nachricht überschnitten haben, betrachten Sie diese Erinnerung bitte als gegenstandslos."
    close = f"Mit freundlichen Grüßen\n{c['company']}"
    return prompt, f"{subj}\n\n{greet}\n\n{p1}\n\n{p2} {p3}\n\n{close}"


def task_overdue_reply(rng):
    client = company(rng)
    own = rng.choice(OWN_COMPANIES)
    n = rng.choice([1, 2, 2, 3, 4])
    invs = []
    for _ in range(n):
        issue = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 300))
        due = issue + timedelta(days=rng.choice([14, 30]))
        amt = round(rng.uniform(80, 6000), 2)
        invs.append({"nr": f"RE-{issue.year}-{rng.randrange(1, 999):03d}", "issue": issue, "due": due, "amt": amt,
                     "status": rng.choice(["overdue", "sent", "overdue"])})
    invs.sort(key=lambda x: x["due"])
    total = round(sum(i["amt"] for i in invs), 2)
    summary = "\n".join(f"- {i['nr']}: fällig {iso(i['due'])}, Betrag {i['amt']:.2f} EUR, Status {i['status']}" for i in invs)
    email = rng.choice(["Nicht hinterlegt", f"info@{rid(rng, 6)}.example"])
    prompt = "\n\n".join(["Entwirf eine professionelle Nachricht auf Deutsch an einen Kunden mit überfälligen Rechnungen.",
                          "Struktur: zuerst eine Betreffzeile in der Form 'Betreff: ...', dann eine Leerzeile, dann der Nachrichtentext.",
                          f"Unternehmen: {own}", f"Kunde: {client}", f"Kunden-E-Mail: {email}",
                          f"Überfällige Rechnungen:\n{summary}",
                          "Ton: freundlich, bestimmt, professionell. Bitte um kurze Rückmeldung und Zahlungsausgleich. Keine Markdown-Formatierung."])
    if n == 1:
        i = invs[0]
        subj = f"Betreff: Offene Rechnung {i['nr']}"
        body = (f"unsere Rechnung {i['nr']} über {de_money(i['amt'])} EUR war am {de_date(i['due'])} fällig und ist bei uns "
                f"noch als offen vermerkt.")
    else:
        subj = f"Betreff: Offene Rechnungen – Bitte um Zahlungsausgleich ({n} Rechnungen)"
        lines = "\n".join(f"Rechnung {i['nr']} über {de_money(i['amt'])} EUR, fällig am {de_date(i['due'])}" for i in invs)
        body = (f"nach unserer Buchhaltung sind folgende Rechnungen noch offen:\n\n{lines}\n\n"
                f"Der offene Gesamtbetrag beläuft sich auf {de_money(total)} EUR.")
    ask = rng.choice(["Bitte gleichen Sie den offenen Betrag zeitnah aus oder geben Sie uns kurz Rückmeldung, falls es Rückfragen gibt "
                      "oder die Zahlung bereits veranlasst wurde.",
                      "Wir bitten Sie um kurzfristigen Zahlungsausgleich. Sollte etwas unklar sein oder die Zahlung bereits unterwegs sein, "
                      "freuen wir uns über eine kurze Rückmeldung."])
    return prompt, f"{subj}\n\nSehr geehrte Damen und Herren,\n\n{body}\n\n{ask}\n\nVielen Dank und freundliche Grüße\n{own}"


LINE_ITEMS = [
    ("website schneller gemacht", "Performance-Optimierung der Website zur Verkürzung der Ladezeiten"),
    ("datenbank geputzt", "Bereinigung und Wartung der Datenbank"),
    ("bad gefliest", "Fliesenarbeiten im Badezimmer"),
    ("rasen gemäht und hecke geschnitten", "Rasenmähen und Heckenschnitt"),
    ("logo gemacht", "Entwurf und Gestaltung eines Logos"),
    ("server neu aufgesetzt", "Neuinstallation und Konfiguration des Servers"),
    ("drucker eingerichtet", "Installation und Einrichtung des Druckers"),
    ("wohnung gestrichen 2 zimmer", "Malerarbeiten: Anstrich von zwei Zimmern"),
    ("telefonat wegen homepage", "Telefonische Beratung zur Website"),
    ("fotos fürs team gemacht", "Fotoshooting mit Teamfotos"),
    ("texte für website geschrieben", "Erstellung von Website-Texten"),
    ("vertrag übersetzt de en", "Übersetzung eines Vertrags aus dem Deutschen ins Englische"),
    ("laptop repariert", "Reparatur eines Laptops"),
    ("wasserhahn getauscht", "Austausch einer Armatur"),
    ("steckdosen gesetzt", "Installation von Steckdosen"),
    ("umzug geholfen 3 mann", "Umzugsdienstleistung mit drei Mitarbeitern"),
    ("büro geputzt", "Reinigung der Büroräume"),
    ("workshop zu excel", "Durchführung eines Excel-Workshops"),
    ("buchhaltung gemacht für märz", "Buchhaltungsleistungen für den Monat März"),
    ("newsletter verschickt", "Erstellung und Versand eines Newsletters"),
    ("instagram posts erstellt", "Erstellung von Instagram-Beiträgen"),
    ("video geschnitten", "Videoschnitt und Nachbearbeitung"),
    ("heizung gewartet", "Wartung der Heizungsanlage"),
    ("dach repariert nach sturm", "Reparatur des Daches nach Sturmschaden"),
    ("fenster eingebaut", "Einbau von Fenstern"),
    ("küche montiert", "Montage einer Küche"),
    ("app bug gefixt", "Fehlerbehebung in der App"),
    ("backup eingerichtet", "Einrichtung einer Datensicherung"),
    ("wlan im büro eingerichtet", "Einrichtung des WLAN-Netzwerks im Büro"),
    ("kundenschulung gemacht", "Schulung von Mitarbeitenden des Kunden"),
    ("tor geschweißt", "Schweißarbeiten am Tor"),
    ("teppich verlegt", "Verlegung von Teppichboden"),
    ("tisch gebaut eiche", "Anfertigung eines Tisches aus Eichenholz"),
    ("baum gefällt", "Baumfällarbeiten"),
    ("seo gemacht", "Suchmaschinenoptimierung der Website"),
    ("shop aufgesetzt", "Einrichtung eines Onlineshops"),
    ("rechnungen sortiert", "Sortierung und Ablage von Belegen"),
    ("musik abgemischt", "Abmischung von Musikaufnahmen"),
    ("hochzeit fotografiert", "Fotografische Begleitung einer Hochzeit"),
    ("präsentation gestaltet", "Gestaltung einer Präsentation"),
    ("kamera installiert", "Installation einer Überwachungskamera"),
    ("e-mails migriert", "Migration der E-Mail-Postfächer"),
    ("domain umgezogen", "Umzug der Domain zu einem neuen Anbieter"),
    ("flyer designed", "Gestaltung eines Flyers"),
    ("auto gereinigt innen", "Innenreinigung eines Fahrzeugs"),
    ("möbel aufgebaut", "Aufbau von Möbeln"),
    ("gutachten geschrieben", "Erstellung eines Gutachtens"),
    ("event betreut", "Betreuung der Veranstaltung vor Ort"),
    ("coaching 1:1", "Einzelcoaching"),
    ("lager aufgeräumt", "Aufräumen und Organisation des Lagers"),
]


def task_line_item(rng):
    raw, formal = rng.choice(LINE_ITEMS)
    if rng.random() < 0.3:
        raw = raw.capitalize()
    company_name = rng.choice(OWN_COMPANIES)
    client = company(rng)
    total = rng.choice([None, round(rng.uniform(100, 5000), 2)])
    parts = ["Schreibe eine professionelle Positionsbeschreibung für eine Rechnung auf Deutsch.",
             "Die Antwort soll direkt einsetzbar sein, ohne Einleitung, ohne Aufzählung, in einem Satz oder kurzen Absatz.",
             f"Kurze Leistungszusammenfassung: {raw}", f"Unternehmen: {company_name}", f"Kunde: {client}"]
    if total is not None:
        parts.append(f"Gesamtangebot bisher: {total:.2f} EUR")
    parts.append("Formuliere die Beschreibung konkret, professionell und abrechnungsfähig.")
    return "\n\n".join(parts), formal + "."


# ─── Rechly help Q&A ──────────────────────────────────────────────────────────

INFINITIVE = re.compile(r"(en|ern|eln)$")


def section_questions(guide, section):
    title = re.sub(r"^\d+\.\s*", "", section["title"]).strip()
    qs = []
    if title.endswith("?"):
        qs.append(title)
    elif INFINITIVE.search(title.split()[-1]) and len(title.split()) <= 7:
        lower = title[0].lower() + title[1:] if not title.split()[0].isupper() else title
        qs.append(f"Wie kann ich in Rechly {lower}?")
        qs.append(f"{title} – wie geht das in Rechly?")
    else:
        qs.append(f"Was muss ich in Rechly zu „{title}“ wissen?")
        qs.append(f"{guide['title']}: {title}?")
    return qs


def section_answer(section):
    parts = []
    for p in section.get("paragraphs") or []:
        parts.append(p)
    steps = section.get("steps") or []
    if steps:
        parts.append("\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
    bullets = section.get("bullets") or []
    if bullets:
        parts.append("\n".join(f"- {b}" for b in bullets))
    if section.get("table"):
        t = section["table"]
        rows = [", ".join(f"{h}: {v}" for h, v in zip(t["headers"], r)) for r in t["rows"]]
        parts.append("\n".join(f"- {r}" for r in rows))
    if section.get("note"):
        parts.append(f"Hinweis: {section['note']}")
    return "\n\n".join(parts).strip()


def help_examples(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = []
    for g in data["guides"]:
        for s in g["sections"]:
            answer = section_answer(s)
            if len(answer) < 40:
                continue
            for q in section_questions(g, s):
                out.append(("help", q, answer))
    return out


# ─── Tool calling over the Rechly MCP tools ───────────────────────────────────

def tc(tool_name, **args):
    return {"role": "assistant", "content": "", "tool_calls": [{"type": "function", "function": {"name": tool_name, "arguments": args}}]}


def tool_result(obj):
    return {"role": "tool", "content": json.dumps(obj, ensure_ascii=False)}


def scenario_create_invoice(rng):
    target = company(rng)
    items = make_order(rng, n_items=rng.choice([1, 1, 2, 3]))
    for it in items:
        if it["unit"] == "Monat" and rng.random() < 0.5:
            it["unit"] = "Stück"
    pay_text, due_days, skonto, immediate = payment_clause(rng)
    short = " ".join(target.split()[:2]) if len(target.split()) > 2 else target
    user = invoice_request_text(rng, short, items, pay_text)
    if rng.random() < 0.5:
        user = rng.choice(["Leg bitte eine Rechnung an: ", "Erstelle mir einen Rechnungsentwurf. ", ""]) + user
    msgs = [{"role": "user", "content": user}, tc("list_clients", search=short)]
    found = rng.random() < 0.85
    cid = rid(rng)
    if found:
        msgs.append(tool_result([{"id": cid, "name": target, "city": rng.choice(CITIES)[0]}]))
        args = {"client_id": cid, "items": [{"description": it["formal"], "quantity": it["q"], "price": it["p"],
                                             "tax_rate_percent": it["vat"], "unit_of_measure": it["unit"]} for it in items]}
        terms = terms_text(due_days, skonto, immediate)
        if terms:
            args["payment_terms"] = terms
        msgs.append(tc("create_invoice", **args))
        nr = f"RE-2026-{rng.randrange(10, 999):03d}"
        gross = round(sum(it["q"] * it["p"] * (1 + it["vat"] / 100) for it in items), 2)
        msgs.append(tool_result({"id": rid(rng), "invoice_number": nr, "status": "draft", "total_gross": gross}))
        msgs.append({"role": "assistant", "content":
                     f"Der Rechnungsentwurf {nr} für {target} ist angelegt ({de_money(gross)} EUR brutto). "
                     f"Bitte prüfe ihn in Rechly und versende ihn anschließend."})
    else:
        msgs.append(tool_result([]))
        msgs.append({"role": "assistant", "content":
                     f"Ich habe keinen Kunden „{short}“ gefunden. Soll ich ihn neu anlegen? Dafür brauche ich "
                     f"den vollständigen Namen sowie Straße mit Hausnummer, Postleitzahl und Ort."})
    return msgs


def scenario_create_client(rng):
    name = company(rng)
    city, plz = rng.choice(CITIES)
    street = f"{rng.choice(STREETS)} {rng.randrange(1, 120)}"
    complete = rng.random() < 0.75
    email = f"kontakt@{rid(rng, 6)}.example" if rng.random() < 0.4 else None
    if complete:
        user = rng.choice([f"Neuer Kunde: {name}, {street}, {plz} {city}", f"Leg den Kunden {name} an – Adresse {street}, {plz} {city}",
                           f"Bitte Kunde anlegen: {name}\n{street}\n{plz} {city}"])
        if email:
            user += f", E-Mail {email}"
        args = {"name": name, "address_line1": street, "postal_code": plz, "city": city}
        if email:
            args["email"] = email
        cid = rid(rng)
        return [{"role": "user", "content": user}, tc("create_client", **args), tool_result({"id": cid, "name": name}),
                {"role": "assistant", "content": f"{name} ist jetzt als Kunde angelegt."}]
    user = rng.choice([f"Leg {name} als Kunden an", f"Neuer Kunde {name} in {city}"])
    missing = "Straße mit Hausnummer und Postleitzahl" if city in user else "Straße mit Hausnummer, Postleitzahl und Ort"
    return [{"role": "user", "content": user},
            {"role": "assistant", "content": f"Gern. Für den Kunden {name} fehlen mir noch: {missing}. Dann lege ich ihn an."}]


def fake_invoices(rng, n, status=None):
    out = []
    for _ in range(n):
        st = status or rng.choice(["draft", "sent", "paid", "sent"])
        out.append({"id": rid(rng), "invoice_number": f"RE-2026-{rng.randrange(1, 999):03d}", "client_name": company(rng),
                    "status": st, "total_gross": round(rng.uniform(50, 8000), 2),
                    "due_date": iso(date(2026, 1, 1) + timedelta(days=rng.randrange(0, 360)))})
    return out


def scenario_list_invoices(rng):
    status, words = rng.choice([("sent", ["offenen", "unbezahlten", "versendeten"]), ("draft", ["Entwürfe", "Rechnungsentwürfe"]),
                                ("paid", ["bezahlten"]), (None, ["letzten"])])
    w = rng.choice(words)
    user = rng.choice([f"Zeig mir meine {w} Rechnungen", f"Welche {w} Rechnungen habe ich?", f"Liste die {w} Rechnungen auf"])
    if status == "draft" and w.startswith(("Entw", "Rech")):
        user = rng.choice(["Welche Entwürfe habe ich noch?", "Zeig mir meine Rechnungsentwürfe"])
    args = {"status": status} if status else {"limit": 10}
    invs = fake_invoices(rng, rng.randrange(0, 5), status)
    msgs = [{"role": "user", "content": user}, tc("list_invoices", **args), tool_result(invs)]
    if not invs:
        msgs.append({"role": "assistant", "content": "Dazu gibt es aktuell keine Rechnungen."})
    else:
        lines = "\n".join(f"- {i['invoice_number']} · {i['client_name']} · {de_money(i['total_gross'])} EUR · fällig {de_date(date.fromisoformat(i['due_date']))}" for i in invs)
        total = sum(i["total_gross"] for i in invs)
        msgs.append({"role": "assistant", "content": f"{len(invs)} Rechnung{'en' if len(invs) > 1 else ''}:\n{lines}\n\nSumme: {de_money(total)} EUR"})
    return msgs


def scenario_mark_paid(rng):
    inv = fake_invoices(rng, 1, "sent")[0]
    new = rng.choice(["paid", "paid", "cancelled", "sent"])
    word = {"paid": "bezahlt", "cancelled": "storniert", "sent": "versendet"}[new]
    if new == "sent":
        inv["status"] = "draft"
    user = rng.choice([f"Markiere {inv['invoice_number']} als {word}", f"{inv['invoice_number']} ist {word}", f"Setz die Rechnung {inv['invoice_number']} auf {word}"])
    msgs = [{"role": "user", "content": user}, tc("list_invoices", limit=50), tool_result(fake_invoices(rng, 2) + [inv]),
            tc("set_invoice_status", invoice_id=inv["id"], status=new),
            tool_result({"applied": False, "invoice_number": inv["invoice_number"], "total_gross": inv["total_gross"], "from": inv["status"], "to": new}),
            {"role": "assistant", "content": f"Soll ich die Rechnung {inv['invoice_number']} über {de_money(inv['total_gross'])} EUR wirklich als {word} markieren? Bitte bestätige mit Ja."}]
    if rng.random() < 0.7:
        msgs += [{"role": "user", "content": rng.choice(["Ja", "ja bitte", "Ja, mach"])},
                 tc("set_invoice_status", invoice_id=inv["id"], status=new, confirm=True),
                 tool_result({"applied": True, "invoice_number": inv["invoice_number"], "status": new}),
                 {"role": "assistant", "content": f"Erledigt: {inv['invoice_number']} ist jetzt als {word} markiert."}]
    else:
        msgs += [{"role": "user", "content": rng.choice(["Nein, doch nicht", "nein"])},
                 {"role": "assistant", "content": f"In Ordnung, die Rechnung {inv['invoice_number']} bleibt unverändert."}]
    return msgs


def scenario_expense(rng):
    vendors = [("Deutsche Bahn", "Bahnfahrt", 7, "Reisekosten"), ("Telekom", "Mobilfunkrechnung", 19, "Telefon"),
               ("Amazon", "Büromaterial", 19, "Büromaterial"), ("Shell", "Tanken", 19, "Kfz-Kosten"),
               ("Restaurant Adria", "Geschäftsessen", 19, "Bewirtung"), ("Thalia", "Fachbuch", 7, "Fachliteratur"),
               ("Adobe", "Creative-Cloud-Abo", 19, "Software"), ("IKEA", "Bürostuhl", 19, "Büroausstattung")]
    v, desc, vat, cat = rng.choice(vendors)
    amt = round(rng.uniform(5, 400), 2)
    d = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 340))
    with_date = rng.random() < 0.6
    user = f"Trag eine Ausgabe ein: {desc} bei {v}, {de_money(amt)} € brutto" + (f" am {de_date(d)}" if with_date else "")
    args = {"vendor_name": v, "amount_gross": amt, "description": desc, "vat_rate_percent": vat, "category": cat}
    if with_date:
        args["date"] = iso(d)
    return [{"role": "user", "content": user}, tc("create_expense", **args), tool_result({"id": rid(rng), "applied": True}),
            {"role": "assistant", "content": f"Die Ausgabe über {de_money(amt)} EUR bei {v} ist gespeichert ({vat} % USt)."}]


def scenario_stats(rng):
    stats = {"draft": rng.randrange(0, 6), "sent": rng.randrange(0, 12), "paid": rng.randrange(5, 80), "cancelled": rng.randrange(0, 3),
             "paid_gross": round(rng.uniform(5000, 150000), 2), "unpaid_gross": round(rng.uniform(0, 30000), 2)}
    user = rng.choice(["Wie viel Geld ist noch offen?", "Wie stehen meine Rechnungen?", "Gib mir einen Überblick über meine Umsätze",
                       "Wie viele Rechnungen sind unbezahlt?"])
    return [{"role": "user", "content": user}, tc("get_stats"), tool_result(stats),
            {"role": "assistant", "content": f"Offen sind {stats['sent']} versendete Rechnungen über {de_money(stats['unpaid_gross'])} EUR. "
                                             f"Bezahlt: {stats['paid']} Rechnungen mit {de_money(stats['paid_gross'])} EUR. "
                                             f"Entwürfe: {stats['draft']}, storniert: {stats['cancelled']}."}]


def scenario_pdf(rng):
    inv = fake_invoices(rng, 1)[0]
    user = rng.choice([f"Ich brauche das PDF von {inv['invoice_number']}", f"Schick mir die {inv['invoice_number']} als PDF"])
    url = f"https://rechly.example/f/{rid(rng, 24)}"
    return [{"role": "user", "content": user}, tc("list_invoices", limit=50), tool_result(fake_invoices(rng, 3) + [inv]),
            tc("get_invoice_pdf", invoice_id=inv["id"]),
            tool_result({"invoice_number": inv["invoice_number"], "download_url": url, "download_url_expires_in_minutes": 15}),
            {"role": "assistant", "content": f"Hier ist das ZUGFeRD-PDF zu {inv['invoice_number']}: {url}\nDer Link ist 15 Minuten gültig."}]


def scenario_product(rng):
    raws, formal, unit, (lo, hi), reduced = rng.choice(SERVICES)
    p = pick_price(rng, lo, hi)
    vat = 7 if reduced else 19
    user = rng.choice([f"Leg ein Produkt an: {formal}, {price_text(rng, p)} netto pro {unit}",
                       f"Neue Leistung speichern: {formal} für {price_text(rng, p)} ({unit})"])
    return [{"role": "user", "content": user},
            tc("create_product", name=formal, price=p, tax_rate_percent=vat, unit_of_measure=unit),
            tool_result({"id": rid(rng), "name": formal}),
            {"role": "assistant", "content": f"„{formal}“ ist als Produkt gespeichert: {de_money(p)} EUR netto pro {unit}, {vat} % USt."}]


SCENARIOS = [(scenario_create_invoice, 5), (scenario_create_client, 3), (scenario_list_invoices, 3), (scenario_mark_paid, 3),
             (scenario_expense, 2), (scenario_stats, 2), (scenario_pdf, 1), (scenario_product, 2)]


def tool_records(rng, n):
    weights = [w for _, w in SCENARIOS]
    out = []
    for conv in range(n):
        fn = rng.choices([f for f, _ in SCENARIOS], weights)[0]
        msgs = fn(rng)
        # One training record per assistant turn: mlx masks all but the last assistant message.
        for k, m in enumerate(msgs):
            if m["role"] == "assistant":
                out.append(("tools", msgs[:k + 1], conv))
    return out


# ─── Legacy domains (reviewed) ────────────────────────────────────────────────

XR_INVENTED = ("vat_id", "tax_id", "street", "postal_code")


def legacy_examples(path):
    keep = {"domain_3_tax_compliance", "domain_4_dunning", "domain_5_skr_expenses", "domain_7_gobd_audit",
            "domain_8_datev_buchungssatz", "domain_6_xrechnung"}
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        q, a = r["conversations"][0]["value"], r["conversations"][1]["value"]
        d = identify_domain(q, a)
        if d not in keep:
            continue
        if d == "domain_6_xrechnung":
            obj = json.loads(a)
            for party in ("seller", "buyer"):
                for k in XR_INVENTED:
                    if obj.get(party, {}).get(k) and obj[party][k] not in q:
                        obj[party][k] = None
            for k in ("invoice_number", "issue_date", "due_date"):
                if obj.get(k) and obj[k] not in q:
                    obj[k] = None
            a = json.dumps(obj, ensure_ascii=False)
        out.append((d.replace("domain_", "legacy_"), q, a))
    return out


# ─── Assembly ─────────────────────────────────────────────────────────────────

APP_TASKS = {"web_parse_invoice": (task_parse_web, 900), "desktop_parse_invoice": (task_parse_desktop, 600),
             "web_line_item": (task_line_item, 250), "web_invoice_note": (task_invoice_note, 200),
             "web_payment_terms": (task_payment_terms, 200), "web_payment_reminder": (task_payment_reminder, 250),
             "web_overdue_reply": (task_overdue_reply, 200)}


def record(task, messages, rng, tools=None):
    if rng.random() < 0.9:
        messages = [{"role": "system", "content": SYSTEM}] + messages
    rec = {"task": task, "messages": messages}
    if tools:
        rec["tools"] = tools
    return rec


def build(seed, scale):
    rng = random.Random(seed)
    records = []
    for task, (fn, n) in APP_TASKS.items():
        seen = set()
        for _ in range(int(n * scale)):
            prompt, answer = fn(rng)
            if prompt in seen:
                continue
            seen.add(prompt)
            records.append(record(task, [{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}], rng))
    for task, q, a in help_examples(ROOT / "data/sources/rechly_help_guides.json"):
        records.append(record(task, [{"role": "user", "content": q}, {"role": "assistant", "content": a}], rng))
    for task, q, a in legacy_examples(ROOT / "data/rechly_german_accounting.jsonl"):
        records.append(record(task, [{"role": "user", "content": q}, {"role": "assistant", "content": a}], rng))
    for task, msgs, conv in tool_records(rng, int(350 * scale)):
        rec = record(task, msgs, rng, tools=RECHLY_TOOLS)
        rec["group"] = f"tools-{conv}"
        rec["messages"] = [m if m["role"] != "system" else {"role": "system", "content": SYSTEM} for m in rec["messages"]]
        records.append(rec)
    return records


def split(records, seed):
    rng = random.Random(seed)
    by = defaultdict(list)
    for r in records:
        by[r["task"]].append(r)
    out = {"train": [], "valid": [], "test": []}
    for task, rs in sorted(by.items()):
        rng.shuffle(rs)
        if task == "help":
            # Help answers are knowledge to memorise: keep every section in train, test on reworded copies.
            out["train"].extend(rs)
            continue
        # Split by conversation so prefixes of one tool dialogue never cross splits.
        groups = defaultdict(list)
        for i, r in enumerate(rs):
            groups[r.get("group", i)].append(r)
        keys = list(groups)
        k = max(2, len(keys) // 20)
        for name, part in (("test", keys[:k]), ("valid", keys[k:2 * k]), ("train", keys[2 * k:])):
            for g in part:
                out[name].extend(groups[g])
    for v in out.values():
        rng.shuffle(v)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "data/generated/rechly_v2")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args()
    records = build(args.seed, args.scale)
    splits = split(records, args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest = {"seed": args.seed, "scale": args.scale, "system_prompt": SYSTEM, "counts": {}, "tasks": {}, "sha256": {}}
    for name, rs in splits.items():
        content = "".join(json.dumps({k: v for k, v in r.items() if k not in ("task", "group")}, ensure_ascii=False) + "\n" for r in rs)
        (args.out / f"{name}.jsonl").write_text(content, encoding="utf-8")
        (args.out / f"{name}.tasks.jsonl").write_text("".join(json.dumps({"task": r["task"]}) + "\n" for r in rs))
        manifest["counts"][name] = len(rs)
        manifest["tasks"][name] = dict(sorted(Counter(r["task"] for r in rs).items()))
        manifest["sha256"][name] = hashlib.sha256(content.encode()).hexdigest()
    (args.out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"counts": manifest["counts"], "train_tasks": manifest["tasks"]["train"]}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
