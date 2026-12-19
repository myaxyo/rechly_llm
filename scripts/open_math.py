"""Everyday invoice maths with written-out steps. Small models get sums right far more often when each step is on paper.

`problems(rng, n, split)` yields {"kind", "q", "a", "answer"}. The wording of split "test" is never used for "train".
"""
from decimal import ROUND_HALF_UP, Decimal as D

CENT = D("0.01")


def r2(x):
    return x.quantize(CENT, ROUND_HALF_UP)


def de(x):
    """1234.5 -> 1.234,50"""
    return f"{r2(D(x)):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def eur(x):
    return de(x) + " €"


def short(x):
    """Amount as people type it: 95 or 1.250 or 12,50"""
    x = D(x)
    return f"{int(x):,}".replace(",", ".") if x == x.to_integral() else de(x)


def num(x):
    return format(D(x).normalize(), "f").replace(".", ",")


def price(rng, lo, hi):
    p = rng.random()
    if p < 0.55:
        return D(rng.randrange(max(1, lo // 5), hi // 5 + 1) * 5)
    if p < 0.8:
        return D(rng.randrange(lo, hi + 1))
    return D(rng.randrange(lo * 100, hi * 100, 10 if p < 0.92 else 1)) / 100


def mul_steps(q, p):
    """q × p, split into easy parts when q is large or not whole."""
    total = r2(q * p)
    whole, frac = int(q), q - int(q)
    tens = whole // 10 * 10
    parts = [D(x) for x in (tens, whole - tens) if x] + ([frac] if frac else [])
    if len(parts) < 2:
        return f"{num(q)} × {eur(p)} = {eur(total)}", total
    inner = " + ".join(f"{num(x)} × {de(p)}" for x in parts)
    vals = " + ".join(de(x * p) if r2(x * p) == x * p else num(x * p) for x in parts)
    return f"{num(q)} × {eur(p)} = {inner} = {vals} = {eur(total)}", total


def pct_steps(rate, base):
    """rate % of base, through steps that are easy to do by hand."""
    v = r2(base * rate / 100)
    if rate == 19:
        fifth, one = base / 5, base / 100
        return f"20 % von {de(base)} sind {num(fifth)}, minus 1 % ({num(one)}) = {eur(v)}", v
    if rate % 10 == 0:
        ten, times = base / 10, rate / 10
        return f"10 % sind {num(ten)}" + (f", mal {num(times)} = {eur(v)}" if times > 1 else f", also {eur(v)}"), v
    if rate > 10:
        big = rate // 10 * 10
        return f"{num(big)} % sind {num(base * big / 100)}, {num(rate - big)} % sind {num(base * (rate - big) / 100)}, zusammen {eur(v)}", v
    return f"1 % sind {num(base / 100)}, mal {num(rate)} = {eur(v)}", v


def div_steps(g, f, n):
    """g ÷ f digit by digit: take away the biggest easy multiple of f until nothing is left."""
    rest, lines, parts = g, [f"{de(g)} ÷ {num(f)}, Schritt für Schritt:"], []
    place = D(1000)
    while place >= CENT:
        digit = int((n - sum(parts, D(0))) / place)
        if digit:
            part = digit * place
            rest_new = rest - part * f
            if abs(rest_new) < CENT and part != 0 and sum(parts, part) == n:
                rest_new = D(0)  # only rounding is left
            lines.append(f"{num(part)} × {num(f)} = {num(part * f)}, Rest {num(rest)} − {num(part * f)} = {num(rest_new)}")
            parts.append(part)
            rest = rest_new
        place /= 10
    lines.append(" + ".join(num(x) for x in parts) + f" = {de(n)}" if len(parts) > 1 else f"Ergebnis: {de(n)}")
    return lines


def add_steps(vals):
    total, lines = vals[0], []
    for v in vals[1:]:
        lines.append(f"{de(total)} + {de(v)} = {de(total + v)}")
        total += v
    return lines, total


def out(kind, q, lines, label, answer, unit=" €"):
    ans = de(answer) if unit == " €" else num(answer)
    return {"kind": kind, "q": q, "a": "\n".join(lines) + f"\n**{label}: {ans}{unit}**", "answer": ans}


WORK = ["Beratung", "Montage", "Gartenarbeit", "Webdesign", "Malerarbeiten", "Reparatur", "Schulung", "Fotografie", "Reinigung", "Programmierung"]
GOODS = ["Ladekabel", "Steckdosen", "Fliesen", "Lampen", "Ordner", "Pflanzen", "Dichtungen", "Bretter", "Schilder", "Filter"]


def gross(rng, test):
    n, rate = price(rng, 20, 4000), D(rng.choice([19, 19, 19, 7]))
    s, tax = pct_steps(rate, n)
    q = rng.choice([f"Ich will {short(n)} € netto verlangen. Was zahlt der Kunde am Ende mit {rate} % MwSt?",
                    f"Auf {short(n)} € kommen noch {rate} Prozent Steuer. Endbetrag?"] if test else
                   [f"Rechne {short(n)} € netto plus {rate} % Umsatzsteuer.", f"Wie viel sind {short(n)} Euro netto in brutto bei {rate} %?",
                    f"{short(n)} € zzgl. {rate} % MwSt, was ist das brutto?", f"What is {short(n)} € plus {rate}% VAT?"])
    return out("gross", q, [f"{rate} % USt: {s}", f"{de(n)} + {de(tax)} = {de(n + tax)}"], "Brutto", n + tax)


def hours(rng, test):
    h = D(rng.choice([2, 3, 4, 5, 6, 7, 8, 12, 14, 16, 18, 24])) + (D("0.5") if rng.random() < 0.3 else 0)
    p, w, rate = price(rng, 35, 140), rng.choice(WORK), D(19)
    s1, net = mul_steps(h, p)
    s2, tax = pct_steps(rate, net)
    q = rng.choice([f"Ich war {num(h)} Stunden beim Kunden für {w}, mein Satz ist {short(p)} €. Was steht mit 19 % MwSt unten auf der Rechnung?",
                    f"{w}: {num(h)} Std., Stundensatz {short(p)} €, dazu die normale Mehrwertsteuer. Wie hoch wird die Rechnung?"] if test else
                   [f"Was kosten {num(h)} Stunden {w} zu {short(p)} € plus 19 % MwSt?", f"{num(h)} Std. {w} à {short(p)} € netto, wie viel ist das brutto mit 19 %?",
                    f"Berechne {num(h)} x {short(p)} € zuzüglich 19 % Umsatzsteuer.", f"How much is {num(h)} hours at {short(p)} € plus 19% VAT?"])
    return out("hours", q, [f"Netto: {s1}", f"19 % USt: {s2}", f"{de(net)} + {de(tax)} = {de(net + tax)}"], "Brutto", net + tax)


def items(rng, test):
    rows = []
    for _ in range(rng.choice([2, 2, 3])):
        if rng.random() < 0.5:
            rows.append((D(rng.randrange(1, 13)), price(rng, 35, 120), "Stunden " + rng.choice(WORK)))
        else:
            rows.append((D(rng.randrange(2, 30)), price(rng, 2, 60), rng.choice(GOODS)))
    vat = rng.random() < 0.6
    lines, vals = [], []
    for n, p, _ in rows:
        s, v = mul_steps(n, p)
        lines.append(s)
        vals.append(v)
    adds, net = add_steps(vals)
    lines += adds
    txt = [f"{num(n)} {w} zu je {short(p)} €" for n, p, w in rows]
    joined = ", ".join(txt[:-1]) + " und " + txt[-1]
    ask = " plus 19 % MwSt" if vat else " netto"
    q = rng.choice([f"Auf dem Auftrag stehen {joined}. Welche Summe{ask} kommt raus?", f"Rechne mir das bitte zusammen: {joined}. Gesamt{ask}?"] if test else
                   [f"Was kosten {joined}{ask}?", f"Summe{ask} für {joined}?", f"Ich berechne {joined}. Wie viel ist das{ask}?"])
    if vat:
        s, tax = pct_steps(D(19), net)
        return out("items", q, lines + [f"19 % USt: {s}", f"{de(net)} + {de(tax)} = {de(net + tax)}"], "Brutto", net + tax)
    return out("items", q, lines, "Netto", net)


def percent(rng, test):
    rate, b = D(rng.choice([3, 5, 8, 10, 12, 15, 20, 25, 30])), price(rng, 20, 5000)
    s, v = pct_steps(rate, b)
    q = rng.choice([f"Ich muss {rate} Prozent von {short(b)} € zurücklegen. Wie viel Geld ist das?", f"{short(b)} €, davon {rate} %. Ergebnis?"] if test else
                   [f"Wie viel sind {rate} % von {short(b)} €?", f"Berechne {rate} Prozent von {short(b)} Euro.", f"What is {rate}% of {short(b)} €?"])
    return out("percent", q, [s], "Ergebnis", v)


def discount(rng, test):
    rate, b, sk = D(rng.choice([5, 10, 15, 20])), price(rng, 50, 4000), rng.random() < 0.6
    if sk:
        rate = D(rng.choice([2, 2, 3]))
    s, v = pct_steps(rate, b)
    if sk:
        q = rng.choice([f"Der Kunde zahlt früh und zieht {rate} % Skonto von {short(b)} € ab. Was kommt auf meinem Konto an?",
                        f"Rechnung {short(b)} €, {rate} Prozent Skonto genutzt. Welcher Betrag wird überwiesen?"] if test else
                       [f"Wie viel sind {short(b)} € abzüglich {rate} % Skonto?", f"Rechnungsbetrag {short(b)} €, {rate} % Skonto. Wie hoch ist der Zahlbetrag?",
                        f"Ziehe {rate} % Skonto von {short(b)} € ab."])
    else:
        q = rng.choice([f"Stammkunde bekommt {rate} Prozent Nachlass auf {short(b)} €. Neuer Preis?", f"Ich senke {short(b)} € um {rate} %. Wo lande ich?"] if test else
                       [f"Was kosten {short(b)} € mit {rate} % Rabatt?", f"{short(b)} € minus {rate} % Rabatt, wie viel bleibt?"])
    return out("discount", q, [f"{rate} %: {s}", f"{de(b)} − {de(v)} = {de(b - v)}"], "Zahlbetrag" if sk else "Neuer Preis", b - v)


def total(rng, test):
    vals = [price(rng, 20, 3000) for _ in range(rng.choice([2, 3, 3, 4]))]
    lines, t = add_steps(vals)
    txt = " €, ".join(short(v) for v in vals[:-1]) + f" € und {short(vals[-1])} €"
    q = rng.choice([f"Noch offen sind {txt}. Wie viel schuldet mir der Kunde insgesamt?", f"Meine Einnahmen diese Woche: {txt}. Zusammen?"] if test else
                   [f"Addiere {txt}.", f"Wie hoch ist die Summe aus {txt}?", f"Offene Rechnungen: {txt}. Wie viel ist das zusammen?"])
    return out("total", q, lines, "Summe", t)


def net(rng, test):
    n, rate = price(rng, 20, 2500), D(rng.choice([19, 19, 7]))
    g = r2(n * (100 + rate) / 100)
    q = rng.choice([f"Auf dem Bon stehen {short(g)} € inklusive {rate} % MwSt. Was war der Preis ohne Steuer?",
                    f"Der Kunde hat {short(g)} € bezahlt, darin stecken {rate} Prozent Umsatzsteuer. Nettobetrag?"] if test else
                   [f"Wie viel netto sind {short(g)} € brutto bei {rate} %?", f"Rechne {short(g)} € brutto auf netto um ({rate} % MwSt).",
                    f"{short(g)} € inkl. {rate} % Umsatzsteuer, wie hoch ist der Nettobetrag?"])
    return out("net", q, div_steps(g, (100 + rate) / 100, n), "Netto", n)


KINDS = {"gross": (gross, 3), "hours": (hours, 4), "items": (items, 4), "percent": (percent, 2), "discount": (discount, 3), "total": (total, 2), "net": (net, 2)}


def problems(rng, n, split):
    fns = [f for f, w in KINDS.values() for _ in range(w)]
    seen, res = set(), []
    while len(res) < n:
        p = fns[len(res) % len(fns)](rng, split == "test")
        if p["q"] not in seen:
            seen.add(p["q"])
            res.append(p)
    return res
