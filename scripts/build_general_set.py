#!/usr/bin/env python3
"""General-knowledge records that keep a Rechly fine-tune from forgetting how to chat.

A narrow fine-tune made the first v2 models answer every free question as if it were an app
task. This mixes in (a) hand-written, checked answers to common German invoicing and tax
questions, and (b) broad everyday questions answered by a stronger Apache-2.0 base model
via local Ollama (self-distillation), half of them under the Rechly system prompt.

Usage:
    python scripts/build_general_set.py --teacher qwen3.5:4b --out data/generated/general
"""
import argparse
import json
import random
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_rechly_dataset import SYSTEM  # noqa: E402

# (question variants, checked answer). German law as of 2026.
FACTS = [
    (["Was ist der Unterschied zwischen 7 und 19 Prozent Umsatzsteuer?",
      "Wann gilt 7 % und wann 19 % Mehrwertsteuer?",
      "Erklär mir kurz den ermäßigten und den regulären Umsatzsteuersatz."],
     "In Deutschland gibt es zwei Umsatzsteuersätze. Der reguläre Satz von 19 % gilt für die meisten "
     "Lieferungen und Leistungen, zum Beispiel Beratung, Handwerk, Software oder Elektronik. Der ermäßigte "
     "Satz von 7 % gilt für bestimmte Güter des Grundbedarfs, die in Anlage 2 zum UStG und in § 12 Abs. 2 UStG "
     "aufgeführt sind, etwa die meisten Lebensmittel, Bücher und Zeitschriften, den öffentlichen Nahverkehr "
     "sowie Hotelübernachtungen. Welcher Satz gilt, hängt also von der Art der Leistung ab, nicht vom Kunden. "
     "Im Zweifel sollte man es mit der Steuerberatung klären."),
    (["Was ist ein Kleinunternehmer?", "Ab wann bin ich kein Kleinunternehmer mehr?",
      "Welche Umsatzgrenzen gelten für die Kleinunternehmerregelung?"],
     "Kleinunternehmer nach § 19 UStG weisen keine Umsatzsteuer aus. Seit 2025 gilt: Der Umsatz im Vorjahr "
     "darf 25.000 € nicht überschritten haben, und im laufenden Jahr darf er 100.000 € nicht überschreiten. "
     "Wird die Grenze von 100.000 € im laufenden Jahr überschritten, endet die Regelung ab diesem Umsatz. "
     "Auf der Rechnung steht dann ein Hinweis wie „Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.“ "
     "Dafür können Kleinunternehmer auch keine Vorsteuer abziehen."),
    (["Welche Pflichtangaben muss eine Rechnung enthalten?", "Was muss auf einer ordnungsgemäßen Rechnung stehen?",
      "Was gehört nach § 14 UStG auf eine Rechnung?"],
     "Nach § 14 Abs. 4 UStG braucht eine Rechnung:\n"
     "1. Name und Anschrift des leistenden Unternehmens und des Leistungsempfängers\n"
     "2. Steuernummer oder Umsatzsteuer-Identifikationsnummer des leistenden Unternehmens\n"
     "3. Ausstellungsdatum\n4. eine fortlaufende, einmalige Rechnungsnummer\n"
     "5. Menge und Art der Lieferung oder Umfang und Art der Leistung\n"
     "6. Zeitpunkt der Lieferung oder Leistung\n"
     "7. das Entgelt, aufgeschlüsselt nach Steuersätzen, sowie vereinbarte Entgeltminderungen wie Skonto\n"
     "8. Steuersatz und Steuerbetrag oder einen Hinweis auf die Steuerbefreiung\n"
     "Für Kleinbetragsrechnungen bis 250 € brutto gelten vereinfachte Angaben (§ 33 UStDV)."),
    (["Was ist eine Kleinbetragsrechnung?", "Bis zu welchem Betrag gilt eine Kleinbetragsrechnung?"],
     "Eine Kleinbetragsrechnung ist eine Rechnung bis 250 € brutto (§ 33 UStDV). Sie braucht weniger Angaben: "
     "Name und Anschrift des leistenden Unternehmens, Ausstellungsdatum, Menge und Art der Leistung, den "
     "Bruttobetrag und den Steuersatz. Name des Kunden, Rechnungsnummer und Steuernummer sind nicht nötig."),
    (["Wie lange muss ich Rechnungen aufbewahren?", "Wie lange gilt die Aufbewahrungsfrist für Rechnungen?"],
     "Rechnungen und andere Buchungsbelege müssen seit 2025 acht Jahre aufbewahrt werden (verkürzt von zehn "
     "Jahren). Bücher, Jahresabschlüsse und Inventare bleiben bei zehn Jahren, Geschäftsbriefe bei sechs Jahren. "
     "Die Frist beginnt mit dem Ende des Kalenderjahres, in dem der Beleg entstanden ist. Elektronische "
     "Rechnungen müssen elektronisch und unveränderbar aufbewahrt werden."),
    (["Muss ich E-Rechnungen schreiben?", "Ab wann ist die E-Rechnung Pflicht?", "Was gilt für die E-Rechnungspflicht?"],
     "Für Rechnungen zwischen Unternehmen in Deutschland (B2B) gilt: Seit dem 1. Januar 2025 müssen alle "
     "Unternehmen E-Rechnungen empfangen können. Ausstellen müssen sie E-Rechnungen ab 2027, wenn der Vorjahresumsatz "
     "über 800.000 € lag, und ab 2028 alle. Bis dahin sind Papier und PDF mit Zustimmung des Empfängers noch erlaubt. "
     "Eine E-Rechnung ist ein strukturiertes Format nach EN 16931, etwa XRechnung oder ZUGFeRD. Ein normales PDF "
     "zählt nicht. Für Kleinbetragsrechnungen bis 250 € und für Rechnungen an Privatkunden gilt die Pflicht nicht."),
    (["Was ist Skonto?", "Wie funktioniert Skonto auf einer Rechnung?"],
     "Skonto ist ein Preisnachlass für schnelle Zahlung, zum Beispiel „2 % Skonto bei Zahlung innerhalb von 10 Tagen, "
     "netto innerhalb von 30 Tagen“. Zahlt der Kunde innerhalb der Skontofrist, darf er den Rechnungsbetrag um den "
     "Prozentsatz kürzen. Die Umsatzsteuer mindert sich dabei entsprechend. Skonto gilt nur, wenn es auf der "
     "Rechnung oder im Vertrag vereinbart ist."),
    (["Was ist Reverse Charge?", "Wann gilt das Reverse-Charge-Verfahren?"],
     "Beim Reverse-Charge-Verfahren (§ 13b UStG) schuldet nicht der Leistende, sondern der Leistungsempfänger "
     "die Umsatzsteuer. Das gilt zum Beispiel für bestimmte Leistungen von Unternehmen aus anderen EU-Ländern an "
     "deutsche Unternehmen und für Bauleistungen unter Bauunternehmen. Die Rechnung wird dann netto ohne "
     "Umsatzsteuer gestellt und braucht den Hinweis „Steuerschuldnerschaft des Leistungsempfängers“."),
    (["Ab wann ist ein Kunde im Zahlungsverzug?", "Wann kommt ein Kunde in Verzug?"],
     "Ein Kunde kommt spätestens 30 Tage nach Fälligkeit und Zugang der Rechnung in Verzug (§ 286 Abs. 3 BGB). "
     "Privatkunden müssen auf diese Folge in der Rechnung hingewiesen werden. Steht ein festes Zahlungsdatum auf "
     "der Rechnung, tritt der Verzug schon mit Ablauf dieses Datums ein. Eine Mahnung macht den Verzug "
     "eindeutig, ist aber bei einem festen Datum nicht nötig."),
    (["Wie hoch sind Verzugszinsen?", "Welche Verzugszinsen darf ich verlangen?"],
     "Nach § 288 BGB betragen die Verzugszinsen bei Privatkunden 5 Prozentpunkte über dem Basiszinssatz und "
     "zwischen Unternehmen 9 Prozentpunkte über dem Basiszinssatz. Von Unternehmen kann man zusätzlich eine "
     "Pauschale von 40 € verlangen. Den aktuellen Basiszinssatz veröffentlicht die Deutsche Bundesbank halbjährlich."),
    (["Wie viele Mahnungen muss ich schicken?", "Gibt es eine Pflicht zu drei Mahnungen?"],
     "Nein, das Gesetz schreibt keine bestimmte Zahl von Mahnungen vor. Üblich sind eine freundliche "
     "Zahlungserinnerung, dann eine Mahnung und eine letzte Mahnung mit Frist. Danach kann man ein gerichtliches "
     "Mahnverfahren oder ein Inkassobüro beauftragen. Jede Mahnung sollte Rechnungsnummer, Betrag und eine neue "
     "Zahlungsfrist nennen."),
    (["Was bedeutet GoBD?", "Was sind die GoBD?"],
     "GoBD steht für „Grundsätze zur ordnungsmäßigen Führung und Aufbewahrung von Büchern, Aufzeichnungen und "
     "Unterlagen in elektronischer Form sowie zum Datenzugriff“. Sie legen fest, wie digitale Buchführung "
     "aussehen muss: vollständig, richtig, zeitgerecht, geordnet und unveränderbar, mit nachvollziehbaren "
     "Änderungen und einer Verfahrensdokumentation."),
    (["Was ist der Unterschied zwischen Netto und Brutto?", "Wie rechne ich von Netto auf Brutto?"],
     "Netto ist der Betrag ohne Umsatzsteuer, Brutto der Betrag mit Umsatzsteuer. Brutto = Netto × (1 + Steuersatz). "
     "Bei 19 %: 100,00 € netto ergeben 119,00 € brutto. Umgekehrt: Netto = Brutto ÷ 1,19, also 119,00 € ÷ 1,19 = 100,00 €."),
    (["Was ist der Unterschied zwischen Angebot und Rechnung?", "Wofür brauche ich ein Angebot?"],
     "Ein Angebot nennt dem Kunden vor dem Auftrag die geplanten Leistungen und Preise. Nimmt der Kunde es an, "
     "entsteht ein Vertrag. Die Rechnung kommt nach der Leistung und fordert die Zahlung. Sie braucht die "
     "Pflichtangaben nach § 14 UStG, das Angebot nicht."),
    (["Was ist eine Gutschrift?", "Was ist der Unterschied zwischen Gutschrift und Stornorechnung?"],
     "Umsatzsteuerlich ist eine Gutschrift eine Rechnung, die der Leistungsempfänger statt des Leistenden "
     "ausstellt. Sie muss dann ausdrücklich „Gutschrift“ heißen. Im Alltag wird das Wort oft für eine Korrektur "
     "verwendet, richtig heißt das aber Rechnungskorrektur oder Stornorechnung. Eine Stornorechnung hebt eine "
     "fehlerhafte Rechnung ganz oder teilweise auf und verweist auf deren Nummer."),
    (["Darf ich eine Rechnungsnummer doppelt vergeben?", "Wie müssen Rechnungsnummern aufgebaut sein?"],
     "Nein. Jede Rechnungsnummer darf nur einmal vergeben werden (§ 14 Abs. 4 Nr. 4 UStG). Sie muss fortlaufend "
     "sein, darf aber Buchstaben und Präfixe enthalten, etwa RE-2026-0042. Lücken sind nicht verboten, sollten "
     "aber erklärbar sein. Rechly vergibt die Nummern automatisch."),
]

TOPICS_DE = [
    "die Photosynthese", "den Unterschied zwischen Wetter und Klima", "wie ein Kühlschrank funktioniert",
    "was Inflation ist", "wie Zinseszins funktioniert", "die Gewaltenteilung in Deutschland", "das Sonnensystem",
    "wie Impfungen wirken", "was ein Algorithmus ist", "die Französische Revolution", "wie Wind entsteht",
    "was künstliche Intelligenz ist", "den Unterschied zwischen GmbH und Einzelunternehmen", "was eine Bilanz ist",
    "wie man ein Budget plant", "was Cashflow bedeutet", "wie eine Steuererklärung grob abläuft", "was ein Kredit ist",
    "die Vorteile von Teilzeitarbeit", "wie man Zeit besser einteilt", "was DSGVO bedeutet", "was eine Firewall macht",
    "wie Passwörter sicherer werden", "was eine Cloud ist", "wie das Internet funktioniert", "was Blockchain ist",
    "wie Solarzellen Strom erzeugen", "warum der Himmel blau ist", "wie Muskeln wachsen", "was Stoffwechsel ist",
    "wie man gesund schläft", "warum Wasser bei 100 Grad kocht", "was ein Euro-Leitzins ist", "was Marketing ist",
    "wie man eine Website plant", "was ein Businessplan enthält", "wie man Kunden gewinnt", "was Networking bringt",
]
FORMS_DE = ["Erkläre {} in einfachen Worten.", "Was ist {}? Bitte kurz.", "Kannst du mir {} in drei Sätzen erklären?",
            "Ich verstehe {} nicht. Hilf mir bitte."]
TASKS_DE = [
    "Schreibe eine kurze, freundliche E-Mail an einen Kunden, dass sich ein Projekt um eine Woche verzögert.",
    "Formuliere eine höfliche Absage auf eine Terminanfrage.",
    "Schreibe drei Ideen für einen Firmennamen für eine Gärtnerei.",
    "Fasse in zwei Sätzen zusammen, warum regelmäßige Backups wichtig sind.",
    "Gib mir fünf Tipps, wie ich als Freelancer pünktlich bezahlt werde.",
    "Schreibe einen kurzen Text für die Startseite eines Malerbetriebs.",
    "Wie bereite ich mich auf ein Gespräch mit meinem Steuerberater vor?",
    "Wie viel sind 15 % von 2.340 €?", "Rechne 1.250 € netto plus 19 % Umsatzsteuer.",
    "Ich habe 3 Stunden zu 85 € und 2 Stunden zu 60 € gearbeitet. Wie hoch ist die Summe?",
    "Übersetze ins Englische: Vielen Dank für Ihren Auftrag. Die Rechnung folgt in den nächsten Tagen.",
    "Übersetze ins Deutsche: Please find attached the invoice for last month.",
    "Was ist ein guter Stundensatz für einen Webdesigner in Deutschland? Gib eine grobe Spanne.",
    "Wie schreibe ich ein Angebot, das professionell wirkt?", "Erstelle eine To-do-Liste für die Gründung eines Kleingewerbes.",
    "Was sollte ich tun, wenn ein Kunde gar nicht mehr antwortet?", "Gib mir ein Rezept für ein schnelles Mittagessen.",
    "Was kann ich am Wochenende in Hamburg unternehmen?", "Wie motiviere ich mich nach einem langen Arbeitstag?",
    "Erkläre den Unterschied zwischen Umsatz und Gewinn.", "Wie organisiere ich meine Belege am besten?",
    "Schreibe einen LinkedIn-Post über die Eröffnung meines Ingenieurbüros.", "Hallo, wer bist du?",
    "Was kannst du alles?", "Danke für deine Hilfe!", "Erzähl mir einen kurzen Witz über Buchhaltung.",
]
TOPICS_EN = ["how invoices differ from receipts", "what VAT is", "how to price freelance work",
             "what a balance sheet shows", "why cash flow matters for small businesses", "how compound interest works"]
FORMS_EN = ["Explain {} briefly.", "Can you tell me {} in simple terms?"]


def questions(rng):
    qs = [f.format(t) for t in TOPICS_DE for f in FORMS_DE]
    qs += TASKS_DE
    qs += [f.format(t) for t in TOPICS_EN for f in FORMS_EN]
    rng.shuffle(qs)
    return qs


def ask(teacher, url, messages):
    body = {"model": teacher, "stream": False, "think": False, "messages": messages,
            "options": {"temperature": 0.3, "num_predict": 700, "num_ctx": 4096}}
    res = requests.post(f"{url}/api/chat", json=body, timeout=600)
    res.raise_for_status()
    data = res.json()
    return (data["message"].get("content") or "").strip(), data.get("done_reason")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--teacher", default="qwen3.5:4b")
    ap.add_argument("--url", default="http://localhost:11434")
    ap.add_argument("--out", type=Path, default=Path("data/generated/general"))
    ap.add_argument("--seed", type=int, default=11)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)

    records = []
    for variants, answer in FACTS:
        for q in variants:
            records.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q},
                                         {"role": "assistant", "content": answer}], "source": "facts"})
            records.append({"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": answer}],
                            "source": "facts"})

    qs = questions(rng)
    for n, q in enumerate(qs, 1):
        for with_system in (True, False):
            msgs = ([{"role": "system", "content": SYSTEM}] if with_system else []) + [{"role": "user", "content": q}]
            answer, reason = ask(args.teacher, args.url, msgs)
            if answer and reason == "stop" and "<think>" not in answer:
                records.append({"messages": msgs + [{"role": "assistant", "content": answer}], "source": "distill"})
        print(f"\r{n}/{len(qs)}", end="", file=sys.stderr, flush=True)
    print(file=sys.stderr)

    rng.shuffle(records)
    n_valid = max(10, len(records) // 20)
    for name, part in (("valid", records[:n_valid]), ("train", records[n_valid:])):
        with open(args.out / f"{name}.jsonl", "w", encoding="utf-8") as f:
            for r in part:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps({"records": len(records), "facts": sum(r["source"] == "facts" for r in records),
                      "questions": len(qs)}))


if __name__ == "__main__":
    main()
