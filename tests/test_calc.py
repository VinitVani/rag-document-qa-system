import pytest

from ragqa.calc import evaluate, fill, format_number


def test_evaluate():
    assert evaluate("16642 * 10000000 / 227181") == pytest.approx(732543.8, rel=1e-6)
    assert evaluate("134,255 * 1000000 / 242,156") == pytest.approx(554415.34, rel=1e-6)
    assert evaluate("-(3 - 5) * 2") == 4
    for bad in ("__import__('os')", "2 ** 10", "x + 1", "1 / 0", "open('f')"):
        with pytest.raises(ValueError):
            evaluate(bad)


def test_format_number():
    assert format_number(732543.8) == "732,544"
    assert format_number(17.25) == "17.2"
    assert format_number(0.125) == "0.12"
    assert format_number(3.0) == "3"


def test_fill():
    text, n = fill("= ₹{{calc: 16642 * 10000000 / 227181}} per employee [1]")
    assert text == "= ₹732,544 per employee [1]" and n == 1
    text, n = fill("{{ calc: 2 ** 100 }} and {{calc:1+1}}")
    assert text == "[could not compute: 2 ** 100] and 2" and n == 1
    assert fill("no calculations") == ("no calculations", 0)
