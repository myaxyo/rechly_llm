"""The worked maths answers are training data, so every equation in them must be right."""
import random
import re

from scripts.open_math import KINDS, problems

N = r"\d[\d.]*(?:,\d+)?"
EQ = re.compile(rf"(?:^|= |, )({N})(?: €)? ([+−×÷]) ({N})(?: €)? = ({N})(?= €|$|,)")


def value(s):
    return float(s.replace(".", "").replace(",", "."))


def test_every_equation_is_right():
    rows, checked = problems(random.Random(1), 3000, "train"), 0
    for p in rows:
        for line in p["a"].split("\n"):
            for a, op, b, c in EQ.findall(line):
                a, b = value(a), value(b)
                result = {"+": a + b, "−": a - b, "×": a * b, "÷": a / b if op == "÷" else 0}[op]
                assert abs(result - value(c)) < 0.0061, line
                checked += 1
            for a, b, c in re.findall(rf"Rest ({N}) − ({N}) = (-?{N})", line):
                assert abs(value(a) - value(b) - value(c)) < 0.0101, line
    assert checked > 3000
    assert {p["kind"] for p in rows} == set(KINDS)


def test_split_wordings_differ():
    train = {p["q"] for p in problems(random.Random(1), 3000, "train")}
    assert not train & {p["q"] for p in problems(random.Random(2), 300, "test")}
