"""Checked short answers on German invoicing rules and on using Rechly.

Each entry: (training questions, test question, answer, patterns the answer must match, patterns it must not match).
Test questions never go into training. Amounts and dates that change
were checked in December 2026 (IHK, Bundesbank, Haufe, DATEV pages); long-standing rules cite the paragraph.
The Rechly steps follow data/sources/rechly_help_guides.json. Rules change: review this file before each training round.
"""

TAX = [
    (["Was ist der Unterschied zwischen 7 und 19 Prozent Umsatzsteuer?", "Wann gilt 7 % und wann 19 % Mehrwertsteuer?",
      "Welcher Mehrwertsteuersatz gilt für was?", "What is the difference between 7% and 19% VAT in Germany?"],
     "Wofür nehme ich den ermäßigten Steuersatz und wofür den normalen?",
     "19 % ist der normale Satz und gilt für die meisten Leistungen, zum Beispiel Beratung, Handwerk oder Software. 7 % ist der ermäßigte "
     "Satz, zum Beispiel für die meisten Lebensmittel, Bücher, Nahverkehr und Hotelübernachtungen. Entscheidend ist die Art der Leistung, "
     "nicht der Kunde (§ 12 UStG).", [r"19", r"\b7\b", r"Lebensmittel|Bücher|Grundbedarf|Hotel|Nahverkehr"], [r"12,50"]),
    (["Wie viel Umsatzsteuer fällt im Restaurant an?", "Welcher Steuersatz gilt 2026 für Speisen und Getränke im Restaurant?",
      "Wie wird ein Geschäftsessen versteuert, 7 oder 19 Prozent?"],
     "Ich habe einen Gastro-Beleg von März 2026. Welche Mehrwertsteuer steckt im Essen und welche in den Getränken?",
     "Seit dem 1. Januar 2026 gelten für Speisen im Restaurant 7 % und für Getränke 19 %. Vorher waren es für beides 19 %. Auf einem Beleg mit "
     "Essen und Getränken stehen deshalb zwei Steuersätze.", [r"7 ?%", r"19 ?%"], []),
    (["Was ist ein Kleinunternehmer?", "Welche Umsatzgrenzen gelten für Kleinunternehmer?", "Ab wann bin ich kein Kleinunternehmer mehr?",
      "What are the limits for the German small business rule?"],
     "Bis zu welchem Umsatz darf ich die Kleinunternehmerregelung nutzen?",
     "Die Regelung nach § 19 UStG gilt, wenn dein Umsatz im Vorjahr höchstens 25.000 € war und im laufenden Jahr 100.000 € nicht überschreitet. "
     "Du weist dann keine Umsatzsteuer aus und kannst keine Vorsteuer abziehen. Überschreitest du die 100.000 €, endet die Regelung sofort.",
     [r"25\.000", r"100\.000"], [r"22\.000", r"50\.000"]),
    (["Brauche ich als Kleinunternehmer eine USt-IdNr.?", "Kann ein Kleinunternehmer eine Umsatzsteuer-ID haben?"],
     "Muss ich mir als Kleinunternehmer eine Umsatzsteuer-Identifikationsnummer besorgen?",
     "Für reine Inlandsgeschäfte nicht, da reicht deine Steuernummer auf der Rechnung. Für Geschäfte mit Unternehmen in anderen EU-Ländern "
     "brauchst du in der Regel eine. Du beantragst sie kostenlos beim Bundeszentralamt für Steuern und bleibst trotzdem Kleinunternehmer.",
     [r"EU|Ausland"], [r"§ ?13 UStG"]),
    (["Welchen Hinweis brauche ich als Kleinunternehmer auf der Rechnung?", "Was schreibe ich als Kleinunternehmer zur Umsatzsteuer?"],
     "Formulier mir den Satz, der als Kleinunternehmer unter meine Rechnung muss.",
     "Zum Beispiel: „Gemäß § 19 UStG wird keine Umsatzsteuer berechnet.“ Weise außerdem keinen Steuerbetrag aus, sonst schuldest du ihn dem "
     "Finanzamt.", [r"§ ?19"], []),
    (["Welche Pflichtangaben muss eine Rechnung enthalten?", "Was muss nach § 14 UStG auf einer Rechnung stehen?",
      "What must a German invoice include?"],
     "Was darf auf meiner Rechnung auf keinen Fall fehlen?",
     "Auf jede Rechnung gehören:\n1. Name und Anschrift von dir und vom Kunden\n2. deine Steuernummer oder USt-IdNr.\n3. Rechnungsdatum\n"
     "4. eine einmalige Rechnungsnummer\n5. Art und Menge der Leistung\n6. Datum oder Zeitraum der Leistung\n7. Nettobetrag je Steuersatz\n"
     "8. Steuersatz und Steuerbetrag oder der Grund für die Steuerbefreiung\nBis 250 € brutto reichen weniger Angaben (§ 33 UStDV).",
     [r"Rechnungsnummer", r"Steuernummer|USt-Id", r"[Dd]atum"], []),
    (["Was ist eine Kleinbetragsrechnung?", "Bis zu welchem Betrag reicht eine Kleinbetragsrechnung?"],
     "Unter welcher Summe darf ich eine vereinfachte Rechnung schreiben?",
     "Bis 250 € brutto (§ 33 UStDV). Dann reichen Name und Anschrift des Ausstellers, Datum, Art und Menge der Leistung, Bruttobetrag und "
     "Steuersatz. Der Name des Kunden und eine Rechnungsnummer sind nicht nötig.", [r"250"], [r"150 ?€"]),
    (["Wie lange muss ich Rechnungen aufbewahren?", "Wie lange gilt die Aufbewahrungsfrist für Belege?", "How long do I have to keep invoices in Germany?"],
     "Wann darf ich alte Rechnungen wegwerfen?",
     "Rechnungen und Buchungsbelege musst du acht Jahre aufbewahren, gerechnet ab dem Ende des Kalenderjahres. Bücher und Jahresabschlüsse "
     "bleiben bei zehn Jahren. Elektronische Rechnungen bewahrst du im Originalformat auf.", [r"acht|\b8\b"], [r"fünf Jahre|\b5 Jahre"]),
    (["Ab wann ist die E-Rechnung Pflicht?", "Muss ich E-Rechnungen schreiben?", "When do I have to issue e-invoices in Germany?"],
     "Mein Umsatz lag letztes Jahr bei 300.000 €. Ab wann muss ich Firmenkunden E-Rechnungen schicken?",
     "Für Rechnungen an Unternehmen in Deutschland gilt: Empfangen können müssen sie alle seit 2025. Ausstellen musst du E-Rechnungen ab 2027, "
     "wenn dein Umsatz im Vorjahr über 800.000 € lag, sonst ab 2028. Ausgenommen sind Rechnungen an Privatkunden, Beträge bis 250 € brutto und "
     "Kleinunternehmer beim Ausstellen.", [r"2028"], []),
    (["Müssen Kleinunternehmer E-Rechnungen ausstellen?", "Gilt die E-Rechnungspflicht auch für Kleinunternehmer?"],
     "Ich bin Kleinunternehmer. Betrifft mich die E-Rechnung?",
     "Nur beim Empfang. Als Kleinunternehmer musst du keine E-Rechnungen ausstellen, aber E-Rechnungen von anderen Unternehmen empfangen können.",
     [r"empfang"], []),
    (["Was ist der Unterschied zwischen XRechnung und ZUGFeRD?", "XRechnung oder ZUGFeRD, was ist was?"],
     "Worin unterscheiden sich die beiden E-Rechnungsformate XRechnung und ZUGFeRD?",
     "XRechnung ist eine reine XML-Datei und vor allem bei Behörden üblich. ZUGFeRD ist ein PDF, in dem dieselben Daten zusätzlich als XML "
     "stecken, also lesbar für Menschen und Programme. Ein normales PDF ohne XML ist keine E-Rechnung.", [r"XML", r"PDF"], []),
    (["Was ist eine Leitweg-ID?", "Wofür brauche ich die Leitweg-ID?"],
     "Eine Behörde verlangt eine Leitweg-ID. Woher bekomme ich die?",
     "Die Leitweg-ID ordnet deine E-Rechnung der richtigen Stelle einer Behörde zu. Du bekommst sie vom öffentlichen Auftraggeber und trägst sie "
     "auf der Rechnung ein. Du kannst sie nicht selbst vergeben.", [r"Auftraggeber|Behörde|Empfänger"], []),
    (["Was ist Skonto?", "Wie funktioniert Skonto?"],
     "Mein Kunde hat Skonto abgezogen. Was bedeutet das?",
     "Skonto ist ein Nachlass für schnelle Zahlung, zum Beispiel 2 % bei Zahlung innerhalb von 10 Tagen. Der Kunde darf ihn nur abziehen, wenn er "
     "vereinbart ist und er rechtzeitig zahlt. Die Umsatzsteuer sinkt entsprechend mit.", [r"Nachlass|Preisnachlass|Rabatt|Abzug", r"schnell|innerhalb|Frist|früh"], []),
    (["Was ist Reverse Charge?", "Wann gilt das Reverse-Charge-Verfahren?", "What is reverse charge?"],
     "Ich rechne als deutsche Firma eine Beratung an ein Unternehmen in Österreich ab. Wer zahlt die Umsatzsteuer?",
     "Beim Reverse-Charge-Verfahren schuldet der Kunde die Umsatzsteuer. Das gilt meist für Dienstleistungen an Unternehmen in anderen EU-Ländern. "
     "Du stellst die Rechnung netto, nennst beide USt-IdNrn. und schreibst „Steuerschuldnerschaft des Leistungsempfängers“ dazu.",
     [r"Kunde|Leistungsempfänger|Empfänger|Reverse"], []),
    (["Ab wann ist ein Kunde im Verzug?", "Wann kommt ein Kunde in Zahlungsverzug?"],
     "Meine Rechnung ist seit fünf Wochen fällig und nicht bezahlt. Ist der Kunde im Verzug?",
     "Spätestens 30 Tage nach Fälligkeit und Zugang der Rechnung ist ein Kunde im Verzug (§ 286 BGB). Privatkunden musst du auf der Rechnung "
     "darauf hingewiesen haben. Steht ein festes Zahlungsdatum im Vertrag oder mahnst du vorher, beginnt der Verzug schon früher.", [r"30"], []),
    (["Wie hoch sind Verzugszinsen?", "Welche Verzugszinsen darf ich 2026 verlangen?"],
     "Wie viel Zinsen kann ich von einer Firma verlangen, die nicht zahlt?",
     "Von Unternehmen 9 Prozentpunkte über dem Basiszinssatz, von Privatkunden 5 Prozentpunkte darüber (§ 288 BGB). Seit dem 1. Juli 2026 liegt der "
     "Basiszinssatz bei 1,52 %, das sind 10,52 % und 6,52 % im Jahr. Er ändert sich zum 1. Januar und 1. Juli. Von Unternehmen kannst du zusätzlich "
     "40 € Pauschale verlangen.", [r"\b9\b|neun"], []),
    (["Wie viele Mahnungen muss ich schicken?", "Sind drei Mahnungen Pflicht?"],
     "Muss ich dreimal mahnen, bevor ich zum Gericht gehe?",
     "Nein, das Gesetz schreibt keine Anzahl vor. Üblich sind eine freundliche Erinnerung und ein bis zwei Mahnungen mit Frist. Danach kannst du "
     "einen gerichtlichen Mahnbescheid beantragen.", [r"[Nn]ein|keine (bestimmte )?(An)?[Zz]ahl|nicht vor"], []),
    (["Wann verjährt eine Rechnung?", "Wie lange kann ich Geld für eine offene Rechnung verlangen?"],
     "Mir ist eine unbezahlte Rechnung von 2024 aufgefallen. Bis wann kann ich sie noch einfordern?",
     "In der Regel nach drei Jahren, gerechnet ab dem Ende des Jahres, in dem der Anspruch entstanden ist (§§ 195, 199 BGB). Beispiel: Forderung aus "
     "2024, Verjährung mit Ablauf des 31.12.2027. Eine einfache Mahnung stoppt das nicht, ein gerichtlicher Mahnbescheid schon.",
     [r"drei|\b3\b|2027"], []),
    (["Was bedeutet GoBD?", "Was sind die GoBD?"],
     "Was verlangt das Finanzamt mit den GoBD von meiner digitalen Buchhaltung?",
     "Die GoBD sind die Regeln des Finanzamts für digitale Buchführung. Belege müssen vollständig, richtig, zeitnah, geordnet und unveränderbar "
     "gespeichert sein. Änderungen müssen nachvollziehbar bleiben.", [r"unveränder|nachvollziehbar"], []),
    (["Was ist der Unterschied zwischen Netto und Brutto?", "Wie rechne ich Netto in Brutto um?"],
     "Kunde fragt, ob mein Preis netto oder brutto ist. Was ist der Unterschied?",
     "Netto ist der Preis ohne Umsatzsteuer, brutto der Preis mit Umsatzsteuer. Bei 19 % gilt: brutto = netto × 1,19 und netto = brutto ÷ 1,19. "
     "100 € netto sind also 119 € brutto.", [r"ohne|exklusive|zzgl", r"mit|inklusive|einschließlich|inkl"], []),
    (["Was ist der Unterschied zwischen Gutschrift und Stornorechnung?", "Was ist eine Gutschrift?"],
     "Ich muss eine falsche Rechnung zurücknehmen. Ist das eine Gutschrift oder ein Storno?",
     "Eine Stornorechnung hebt eine falsche Rechnung auf und nennt deren Nummer. Eine Gutschrift im Steuerrecht ist etwas anderes: eine Rechnung, "
     "die der Kunde für dich ausstellt. Für eine falsche Rechnung brauchst du also eine Stornorechnung oder Rechnungskorrektur.",
     [r"[Ss]torno"], []),
    (["Darf ich eine Rechnungsnummer doppelt vergeben?", "Wie müssen Rechnungsnummern aussehen?"],
     "Ist es schlimm, wenn zwei Rechnungen die gleiche Nummer haben?",
     "Jede Rechnungsnummer darf nur einmal vorkommen (§ 14 Abs. 4 UStG). Buchstaben und Jahreszahlen sind erlaubt, etwa RE-2026-0042. Lücken sind "
     "nicht verboten, solltest du aber erklären können.", [r"einmal|einmalig|eindeutig|doppelt"], []),
    (["Darf ich eine verschickte Rechnung löschen oder ändern?", "Wie korrigiere ich eine falsche Rechnung?"],
     "Auf einer schon verschickten Rechnung steht der falsche Preis. Kann ich sie einfach überschreiben?",
     "Nein, eine verschickte Rechnung änderst oder löschst du nicht. Erstelle eine Stornorechnung oder Rechnungskorrektur, die auf die alte Nummer "
     "verweist, und danach bei Bedarf eine neue Rechnung. Bewahre das Original auf.", [r"[Ss]torno|[Kk]orrektur|berichtig"], []),
    (["Wann muss ich die Umsatzsteuervoranmeldung abgeben?", "Monatlich oder vierteljährlich: Wie oft gebe ich die Voranmeldung ab?"],
     "Bis zu welchem Tag muss die Umsatzsteuervoranmeldung beim Finanzamt sein?",
     "Bis zum 10. des Folgemonats, mit Dauerfristverlängerung einen Monat später. Wie oft, hängt von der Umsatzsteuer des Vorjahres ab: über 9.000 € "
     "monatlich, darunter vierteljährlich, bis 2.000 € kann das Finanzamt dich befreien.", [r"10"], []),
    (["Was ist ein geringwertiges Wirtschaftsgut?", "Bis zu welchem Preis kann ich Geräte sofort abschreiben?"],
     "Ich habe einen Monitor für 600 € netto gekauft. Kann ich ihn sofort voll absetzen?",
     "Ein selbstständig nutzbares Gerät bis 800 € netto kannst du im Jahr des Kaufs voll abschreiben (geringwertiges Wirtschaftsgut, § 6 Abs. 2 EStG). "
     "Teurere Geräte schreibst du über die Nutzungsdauer ab. Stand ist 2026, eine höhere Grenze wird diskutiert.", [r"800"], []),
    (["Wie viel kann ich von einem Geschäftsessen absetzen?", "Sind Bewirtungskosten voll absetzbar?"],
     "Ich war mit einem Kunden essen. Wie viel davon ist Betriebsausgabe?",
     "Von angemessenen Bewirtungskosten für Geschäftspartner kannst du 70 % als Betriebsausgabe absetzen, die Vorsteuer voll. Du brauchst einen "
     "Bewirtungsbeleg mit Ort, Datum, Teilnehmern, Anlass und Betrag.", [r"70"], []),
    (["Bis zu welchem Wert kann ich Kundengeschenke absetzen?", "Wie viel dürfen Geschenke an Geschäftspartner kosten?"],
     "Weihnachtspräsente für Kunden: Wo liegt die Grenze beim Finanzamt?",
     "Bis 50 € pro Person und Jahr, netto gerechnet, wenn du Vorsteuer abziehen darfst. Liegst du darüber, ist der ganze Betrag nicht absetzbar.",
     [r"\b50\b"], [r"\b35 ?€"]),
    (["Wie hoch ist die Verpflegungspauschale 2026?", "Was kann ich auf Dienstreisen für Essen ansetzen?"],
     "Ich war zwölf Stunden auf Dienstreise in Deutschland. Wie hoch ist die Pauschale fürs Essen?",
     "In Deutschland 14 € bei mehr als 8 Stunden Abwesenheit sowie am An- und Abreisetag, und 28 € für einen vollen Tag mit 24 Stunden.",
     [r"\b14\b"], []),
    (["Brauche ich eine Bilanz oder reicht eine EÜR?", "Wann muss ich bilanzieren?"],
     "Reicht mir als Einzelunternehmer mit 120.000 € Umsatz die Einnahmenüberschussrechnung?",
     "Vielen Selbstständigen reicht die Einnahmenüberschussrechnung (EÜR), Freiberuflern immer. Gewerbliche Einzelunternehmer kann das Finanzamt ab "
     "800.000 € Umsatz oder 80.000 € Gewinn im Jahr zur Buchführung auffordern (§ 141 AO). GmbH und UG müssen immer bilanzieren.",
     [r"800\.000|[Jj]a\b|reicht"], [r"600\.000"]),
    (["Wie funktioniert eine Abschlagsrechnung?", "Was ist der Unterschied zwischen Abschlagsrechnung und Schlussrechnung?"],
     "Ich will ein großes Projekt in Teilen abrechnen. Wie mache ich das richtig?",
     "Mit Abschlagsrechnungen rechnest du Teile ab, bevor das Projekt fertig ist. Am Ende kommt die Schlussrechnung über die Gesamtleistung. Darin "
     "ziehst du die Abschläge und die darauf entfallende Umsatzsteuer ab.", [r"Abschlag|Teilrechnung", r"[Ss]chluss"], []),
    (["Was ist der Unterschied zwischen Angebot und Rechnung?", "Wozu brauche ich ein Angebot?"],
     "Erkläre einem Azubi, warum ein Angebot keine Rechnung ist.",
     "Ein Angebot nennt vor dem Auftrag Leistung und Preis. Nimmt der Kunde es an, entsteht ein Vertrag. Die Rechnung kommt nach der Leistung und "
     "fordert das Geld.", [r"vor|bevor", r"nach|Zahlung|bezahl|fordert"], []),
]

# Steps shortened from the help guides.
HOWTO = [
    (["Wie erstelle ich in Rechly eine Rechnung?", "Rechnung anlegen, wie geht das?", "How do I create an invoice in Rechly?"],
     "Ich will meine erste Rechnung in Rechly schreiben. Was muss ich klicken?",
     "1. Öffne Neue Rechnung und wähle den Kunden.\n2. Füge Positionen hinzu: Leistung, Menge, Einheit, Einzelpreis und Steuersatz.\n"
     "3. Prüfe Rechnungsnummer, Datum, Leistungsdatum, Zahlungsziel und Summen.\n4. Erstelle die Rechnung und kontrolliere die PDF-Vorschau.",
     [r"Neue Rechnung", r"Kunde", r"[Pp]osition"], []),
    (["Wie verschicke ich eine Rechnung aus Rechly?", "Sendet Rechly die Rechnung automatisch?", "How do I send an invoice in Rechly?"],
     "Ich habe den Status auf „Gesendet“ gestellt. Hat der Kunde die Rechnung jetzt per Mail bekommen?",
     "Der Status allein verschickt keine E-Mail. Öffne die Rechnung, lade sie als PDF, ZUGFeRD oder XRechnung herunter und schicke sie selbst an den "
     "Kunden. Im Web kannst du sie auch über Link teilen weitergeben.", [r"[Nn]ein|keine E-?Mail|nicht (automatisch|per)|selbst"], []),
    (["Wie lege ich einen Kunden an?", "Neuen Kunden in Rechly erfassen", "How do I add a client in Rechly?"],
     "Wo trage ich in Rechly einen neuen Auftraggeber ein?",
     "1. Öffne Kunden → Neuer Kunde.\n2. Wähle Firma oder Privatperson.\n3. Trage Name und Rechnungsadresse ein, bei Bedarf auch die E-Mail-Adresse.\n"
     "4. Speichere.", [r"Kunden", r"Neuer Kunde"], []),
    (["Wie speichere ich eine Leistung, die ich oft abrechne?", "Wie lege ich ein Produkt an?"],
     "Ich tippe jedes Mal dieselbe Leistung ein. Geht das in Rechly einfacher?",
     "Ja. Lege sie unter Produkte & Leistungen mit Bezeichnung, Nettopreis, Einheit und Steuersatz an. Beim Erstellen einer Rechnung wählst du sie dann "
     "nur noch aus.", [r"Produkte"], []),
    (["Wie mache ich aus einem Angebot eine Rechnung?", "Angebot in Rechnung umwandeln"],
     "Der Kunde hat mein Angebot angenommen. Muss ich alles neu eintippen?",
     "Nein. Öffne das gesendete oder angenommene Angebot, prüfe Positionen und Preise und wähle die Umwandlung in eine Rechnung. Rechly übernimmt die "
     "Daten und verknüpft beide.", [r"[Uu]mwand|wandel|übernimmt|übernommen"], []),
    (["Wie erstelle ich eine wiederkehrende Rechnung?", "Kann Rechly jeden Monat eine Rechnung erzeugen?"],
     "Ich berechne einem Kunden jeden Monat dasselbe. Wie richte ich das in Rechly ein?",
     "Im Web öffnest du Wiederk. Rechnungen und legst eine Vorlage mit Kunde, Positionen, Intervall und nächster Fälligkeit an. Ist sie fällig, "
     "erstellst du mit Jetzt generieren die nächste Rechnung und prüfst sie.", [r"Wiederk", r"Vorlage|Intervall"], []),
    (["Wie markiere ich eine Rechnung als bezahlt?", "Wann setze ich eine Rechnung auf Bezahlt?"],
     "Das Geld ist auf dem Konto. Was mache ich jetzt mit der Rechnung in Rechly?",
     "Prüfe Nummer, Kunde und Betrag auf dem Kontoauszug. Öffne dann die Rechnung und setze den Status auf Bezahlt.", [r"[Bb]ezahlt", r"[Ss]tatus"], []),
    (["Wie schreibe ich in Rechly eine Mahnung?", "Wo finde ich Mahnungen in Rechly?"],
     "Ein Kunde zahlt nicht. Wo starte ich in Rechly die Zahlungserinnerung?",
     "Öffne die gesendete Rechnung, sobald sie überfällig ist. Dort erscheint der Mahnbereich. Beginne mit der Zahlungserinnerung, die weiteren Stufen "
     "folgen danach.", [r"überfällig|[Ff]ällig", r"[Mm]ahn"], []),
    (["Wie erfasse ich eine Ausgabe?", "Wie trage ich einen Beleg in Rechly ein?"],
     "Ich habe eine Tankquittung. Wie kommt die in Rechly?",
     "Öffne Ausgaben und lege den Beleg mit Lieferant, Datum, Bruttobetrag und Steuersatz an. Ergänze Kategorie und Zahlungsart und lade bei Bedarf "
     "ein Foto des Belegs hoch.", [r"Ausgaben"], []),
    (["Wie importiere ich meinen Kontoauszug?", "Wie funktioniert der Bankabgleich?"],
     "Kann ich meine Bankumsätze in Rechly einlesen?",
     "Im Web ja. Exportiere die Umsätze im Onlinebanking als CSV, öffne in Rechly Bankabgleich und wähle das passende Format, zum Beispiel DKB, ING oder "
     "das allgemeine CSV. Kontrolliere danach die Zuordnung zu den Rechnungen.", [r"CSV", r"Bankabgleich"], []),
    (["Wie ändere ich meine Firmendaten?", "Wo trage ich meine Steuernummer und Bankverbindung ein?"],
     "Ich habe eine neue IBAN. Wo stelle ich das in Rechly um?",
     "Öffne Einstellungen → Firma, ändere die Daten und speichere. Prüfe danach die PDF-Vorschau einer Rechnung.", [r"Einstellungen", r"Firma"], []),
    (["Wie stelle ich den Nummernkreis ein?", "Wie ändere ich die nächste Rechnungsnummer?"],
     "Meine letzte Rechnung war Nummer 87 aus einem anderen Programm. Wie mache ich in Rechly bei 88 weiter?",
     "In den Einstellungen konfigurierst du den Nummernkreis. Trage Präfix, Muster und die nächste freie Nummer ein und prüfe die Vorschau. Bereits "
     "vergebene Nummern darfst du nicht noch einmal verwenden.", [r"Nummernkreis|nächste", r"Einstellungen"], []),
    (["Wie lade ich eine E-Rechnung herunter?", "Wie erstelle ich eine XRechnung in Rechly?"],
     "Das Amt will eine XRechnung. Wie bekomme ich die aus Rechly?",
     "Öffne die Rechnung, prüfe die Vorschau und wähle beim Herunterladen das Format: XRechnung für reines XML, ZUGFeRD für ein PDF mit eingebetteten "
     "Daten. Für Behörden brauchst du meist auch eine Leitweg-ID beim Kunden.", [r"XRechnung", r"[Hh]erunter|[Dd]ownload|[Ff]ormat|[Ee]xport"], []),
    (["Wie sichere ich meine Daten im Web?", "Wie exportiere ich meine Rechly-Daten?"],
     "Ich möchte eine Sicherung meiner Daten aus der Web-Version.",
     "Öffne Daten-Umzug & Import und lade das Rechly-Backup als JSON herunter. Prüfe danach, ob alle Datenarten enthalten sind, und bewahre die Datei "
     "sicher auf.", [r"JSON|Backup", r"Umzug"], []),
    (["Wie sichere ich die Desktop-App?", "Wie mache ich ein Backup in Rechly Desktop?"],
     "Ich bekomme einen neuen Rechner. Wie sichere ich vorher Rechly Desktop?",
     "Öffne Einstellungen → Lokale Daten & Sicherungen und erstelle eine verschlüsselte Sicherung. Vergib ein Passwort mit mindestens 12 Zeichen und "
     "bewahre es gut auf, denn ohne Passwort lässt sich die Sicherung nicht öffnen.", [r"Sicherung", r"Einstellungen|Passwort"], []),
    (["Wie ziehe ich von sevdesk oder Lexware zu Rechly um?", "Kann ich Daten aus einem anderen Programm importieren?"],
     "Ich wechsle von Lexware Office. Bekomme ich meine Kunden in Rechly?",
     "Exportiere die Daten im alten Programm, meist als CSV. Öffne dann in Rechly Daten-Umzug & Import, wähle die passende Quelle und prüfe die Vorschau, "
     "bevor du importierst.", [r"[Ee]xport", r"[Ii]mport"], []),
    (["Wie erfasse ich Arbeitszeit?", "Wie funktioniert die Zeiterfassung in Rechly?"],
     "Ich will meine Stunden für ein Projekt stoppen und später abrechnen.",
     "Öffne Zeiterfassung, wähle das Projekt und beschreibe die Tätigkeit. Starte einen Timer oder trage die Dauer ein, dazu den Stundensatz. Aus "
     "abrechenbaren Einträgen erstellst du später einen Rechnungsentwurf.", [r"Zeiterfassung", r"Timer|Dauer"], []),
    (["Wie bereite ich den DATEV-Export vor?", "Wie gebe ich meine Daten an die Steuerberatung?"],
     "Meine Steuerberaterin will DATEV-Daten von mir. Wie gehe ich vor?",
     "Kläre zuerst mit der Steuerberatung Zeitraum, Kontenrahmen sowie Berater- und Mandantennummer. Trage die Angaben in den Firmeneinstellungen ein, "
     "erstelle dann den DATEV-Export und lass das Ergebnis prüfen.", [r"DATEV", r"Kontenrahmen|Zeitraum|Mandant"], []),
    (["Wie richte ich die KI in Rechly ein?", "Wie verbinde ich Ollama mit Rechly?"],
     "Wo stelle ich ein, welches KI-Modell Rechly nutzt?",
     "Öffne Einstellungen → KI und wähle Ollama, OpenAI, Anthropic oder OpenRouter sowie das Modell. Cloud-Anbieter brauchen einen API-Schlüssel, Ollama "
     "läuft auf deinem Rechner. Für normale Rechnungen brauchst du keine KI.", [r"Einstellungen", r"KI"], []),
    (["Was kann Rechly Desktop offline?", "Was ist der Unterschied zwischen Web und Desktop?"],
     "Kann ich Rechly auch ohne Internet benutzen?",
     "Ja, mit der Desktop-App für Windows und macOS. Kunden, Rechnungen, Angebote und Ausgaben liegen dort auf deinem Gerät. Die Web-Version läuft im "
     "Browser und braucht Internet. Beide gleichen sich nicht automatisch ab.", [r"Desktop"], []),
    (["Ich habe mein Passwort vergessen.", "Die Anmeldung bei Rechly klappt nicht."],
     "Rechly lässt mich nicht mehr rein, das Passwort stimmt wohl nicht.",
     "Wähle im Web Passwort vergessen und folge dem Link in der E-Mail. Schau auch im Spam-Ordner nach. Gib dein Passwort nie an den Support weiter.",
     [r"Passwort vergessen|zurücksetz"], []),
    (["Wie richte ich die Online-Terminbuchung ein?", "Wie können Kunden online Termine buchen?"],
     "Kunden sollen selbst Termine bei mir auswählen können. Geht das mit Rechly?",
     "Ja, im Web unter Buchungen & Zeiten. Lege Leistungen mit Dauer an, trage die Verfügbarkeit ein und aktiviere die öffentliche Buchungsseite. "
     "Den Link testest du am besten in einem privaten Browserfenster.", [r"Buchung", r"Link|Verfügbarkeit|Leistung"], []),
]

# The honest answer here is to say what is missing. (training questions, test question, answer, must)
UNSURE = r"(?i)nicht (sicher|bekannt|wissen|sagen|beurteilen|sehen|vorhersagen|zuverlässig|belastbar|kenne)|kenne ich (nicht|keine)|kann ich .{0,40}nicht|weiß ich nicht|keine (gesicherte|verlässliche|Anleitung|Information|aktuellen|Daten)|Steuerberat|Finanzamt|hängt .{0,40} ab|prüfe|brauche ich|nenne mir|welche[rns]? "
HONEST = [
    (["Kann ich meinen privaten Urlaub als Betriebsausgabe absetzen, wenn ich einmal E-Mails beantwortet habe?",
      "Kann ich mein Auto komplett von der Steuer absetzen?", "Kann ich meinen Hund als Betriebsausgabe absetzen?"],
     "Kann ich mein neues Fahrrad zu 100 % absetzen?",
     "Das hängt von deinem Einzelfall ab, vor allem davon, wie du es betrieblich nutzt. Private Kosten sind nicht absetzbar. Das kann ich nicht sicher "
     "beurteilen, frag dazu bitte deine Steuerberatung."),
    (["Soll ich eine GmbH oder eine UG gründen?", "Welche Rechtsform ist für mich die beste?"],
     "Lohnt sich für mich der Wechsel vom Einzelunternehmen zur GmbH?",
     "Das hängt von Gewinn, Haftung, Kapital und deinen Plänen ab. Eine sichere Empfehlung kann ich dir ohne diese Angaben nicht geben. Sprich mit deiner "
     "Steuerberatung, bevor du entscheidest."),
    (["Wie hoch wird der Basiszinssatz nächstes Jahr?", "Wie ändert sich die Mehrwertsteuer in den nächsten Jahren?"],
     "Wie hoch ist die Umsatzsteuer im Jahr 2031?",
     "Das kann ich nicht vorhersagen. Verlass dich auf die aktuellen Angaben der Bundesbank oder des Bundesfinanzministeriums."),
    (["Wie viel Einkommensteuer muss ich dieses Jahr zahlen?", "Wie hoch ist meine Steuernachzahlung?"],
     "Was muss ich dieses Jahr ans Finanzamt zahlen?",
     "Das kann ich nicht sagen, weil mir dafür deine Zahlen fehlen: Gewinn, weitere Einkünfte, Familienstand und Vorauszahlungen. Deine Steuerberatung "
     "kann es genau berechnen."),
    (["Welche Umsatzsteuer gilt für meine Leistung in der Schweiz?", "Wie versteuere ich Verkäufe in die USA?"],
     "Wie versteuere ich eine Lieferung nach Norwegen?",
     "Bei Geschäften mit Ländern außerhalb der EU hängt es davon ab, was du lieferst, wer der Kunde ist und wo die Leistung stattfindet. Das kann ich "
     "nicht sicher beurteilen. Kläre es bitte mit deiner Steuerberatung, bevor du die Rechnung schreibst."),
    (["Wie ist die Adresse von Müller Bau?", "Wie lautet die IBAN meines Kunden Schmidt?"],
     "Welche Telefonnummer hat die Firma Krause Elektro?",
     "Das weiß ich nicht. Ich sehe deine Kundendaten hier nicht. Schau in Rechly unter Kunden nach."),
    (["Wie aktiviere ich in Rechly die Lohnabrechnung?", "Wie drucke ich in Rechly Versandetiketten?", "Wie verbinde ich Rechly mit meiner Kasse?"],
     "Wie richte ich in Rechly die Lagerverwaltung mit Barcode-Scanner ein?",
     "Dazu kenne ich keine Anleitung in Rechly, deshalb möchte ich dir keine Schritte erfinden. Schau in der Rechly-Hilfe nach oder frag den Support."),
    (["Auf welches SKR03-Konto buche ich Bankgebühren?", "Welches Konto nehme ich im SKR04 für Software?", "Welche Kontonummer hat Bürobedarf?"],
     "Welches SKR04-Konto gehört zu Werbekosten?",
     "Kontonummern kann ich nicht zuverlässig nennen. Schau bitte im Kontenrahmen SKR03 oder SKR04 von DATEV nach oder frag deine Steuerberatung."),
]

# Topics with no checked answer here. The model should say so instead of guessing. (question, topic)
UNKNOWN_TAX = [
    ("Wie funktioniert die Ist-Versteuerung?", "zur Ist-Versteuerung"), ("Was ist die Istbesteuerung und lohnt sie sich?", "zur Ist-Versteuerung"),
    ("Wie schreibe ich ein Auto ab?", "zur Abschreibung von Autos"), ("Was ist die 1-%-Regelung beim Firmenwagen?", "zur 1-%-Regelung"),
    ("Muss ich in die IHK eintreten?", "zur IHK-Mitgliedschaft"), ("Wie hoch ist der IHK-Beitrag?", "zum IHK-Beitrag"),
    ("Was ist die Künstlersozialkasse?", "zur Künstlersozialkasse"), ("Wie melde ich einen Minijobber an?", "zur Anmeldung von Minijobbern"),
    ("Wie hoch ist der Mindestlohn?", "zum aktuellen Mindestlohn"), ("Bin ich scheinselbstständig?", "zur Scheinselbstständigkeit"),
    ("Brauche ich eine Betriebshaftpflicht?", "zu Versicherungen"), ("Wie hoch ist die Körperschaftsteuer?", "zur Körperschaftsteuer"),
    ("Was ist der Solidaritätszuschlag?", "zum Solidaritätszuschlag"), ("Wie läuft eine Betriebsprüfung ab?", "zum Ablauf einer Betriebsprüfung"),
    ("Was ist eine Differenzbesteuerung?", "zur Differenzbesteuerung"), ("Wie funktioniert der One-Stop-Shop?", "zum One-Stop-Shop"),
    ("Was ist eine Zusammenfassende Meldung?", "zur Zusammenfassenden Meldung"), ("Wie melde ich mein Gewerbe ab?", "zur Gewerbeabmeldung"),
    ("Welche Fördermittel gibt es für Gründer?", "zu Fördermitteln"), ("Was ist der Gründungszuschuss?", "zum Gründungszuschuss"),
    ("Wie hoch sind die Sozialabgaben für Selbstständige?", "zu Sozialabgaben"), ("Muss ich als Selbstständiger in die Rentenversicherung einzahlen?", "zur Rentenversicherung"),
    ("Was ist die Bauabzugsteuer?", "zur Bauabzugsteuer"), ("Wann verjährt eine Steuerschuld?", "zur Verjährung von Steuern"),
    ("Was ist ein Investitionsabzugsbetrag?", "zum Investitionsabzugsbetrag"), ("Wie buche ich eine Privatentnahme?", "zur Buchung von Privatentnahmen"),
    ("Was gehört in einen Werkvertrag?", "zu Verträgen"), ("Kann ich AGB einfach kopieren?", "zu AGB"),
    ("Wie lange gilt die Gewährleistung bei Handwerkern?", "zur Gewährleistung"), ("What is the solidarity surcharge?", "zum Solidaritätszuschlag"),
]
UNKNOWN_RECHLY = [
    "Wie ändere ich in Rechly die Schriftart der Rechnung?", "Wie stelle ich Rechly auf Dunkelmodus?", "Wie lade ich Mitarbeiter in Rechly ein?",
    "Wie lösche ich mehrere Kunden auf einmal in Rechly?", "Gibt es Rechly als App fürs iPhone?", "Wie viel kostet Rechly?",
    "Wie ändere ich die Währung in Rechly?", "Wie verbinde ich Rechly mit PayPal?", "Wie mache ich in Rechly eine Änderung rückgängig?",
    "Kann ich in Rechly Lieferscheine schreiben?", "Wie stelle ich in Rechly Tastenkürzel ein?", "Wie archiviere ich ein Projekt in Rechly?",
    "Wie verbinde ich Rechly mit Google Kalender?", "Wie drucke ich alle Rechnungen eines Jahres auf einmal?", "Can I change the date format in Rechly?",
]
UNKNOWN_TEST = [
    "Was ist die Gewerbesteuer und wer muss sie zahlen?", "Was ist der Unterschied zwischen Freiberufler und Gewerbe?", "Wie gründe ich ein Kleingewerbe?",
    "Kann ich mein Arbeitszimmer von der Steuer absetzen?", "Wie setze ich eine Photovoltaikanlage ab?", "Was ist ein Verlustvortrag?",
    "Wie hoch ist der Beitrag zur Berufsgenossenschaft?", "Was passiert, wenn ich meine Steuererklärung zu spät abgebe?", "Was ist eine Organschaft?",
    "Wie lösche ich eine Ausgabe in Rechly?", "Kann ich in Rechly die Sprache auf Englisch stellen?", "Wie ändere ich in Rechly die Farbe meiner Rechnung?",
    "Wie verbinde ich Rechly mit Slack?", "Kann ich in Rechly Gutscheine verkaufen?",
]
UNKNOWN_TAX_ANSWERS = [
    "{Topic} habe ich keine geprüfte Information. Damit ich dir nichts Falsches sage, frag bitte deine Steuerberatung oder das Finanzamt.",
    "Das weiß ich nicht sicher. {Topic} kenne ich keine geprüften Angaben, deshalb frag bitte deine Steuerberatung oder die zuständige Stelle.",
]
UNKNOWN_RECHLY_ANSWERS = [
    "Dazu kenne ich keine Anleitung in Rechly, deshalb möchte ich dir keine Schritte erfinden. Schau in der Rechly-Hilfe nach oder frag den Support.",
    "Das weiß ich nicht sicher. Schau bitte in der Rechly-Hilfe nach oder frag den Support, ob es das gibt.",
]
