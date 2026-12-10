import pytest
from ucolor import UColor, ColorMode


@pytest.fixture(autouse=True)
def force_truecolor():
    UColor.force_mode(ColorMode.TRUE_COLOR)
    yield
    UColor.force_mode(ColorMode.AUTO)


def test_rgb_to_hex_and_back():
    c = UColor.rgb(255, 100, 50)
    assert c.to_hex() == "#FF6432"
    c2 = UColor.hex(c.to_hex())
    assert c.to_rgb() == c2.to_rgb()


def test_hex_to_rgb():
    assert UColor.hex("#FF6432").to_rgb() == (255, 100, 50)


def test_hex_shorthand_to_rgb():
    assert UColor.hex("#F00").to_rgb() == (255, 0, 0)


def test_rgb_to_hsl_round_trip():
    orig = (173, 216, 230)
    c = UColor.rgb(*orig)
    hsl = c.to_hsl()
    c2 = UColor.hsl(*hsl)
    result = c2.to_rgb()
    for i in range(3):
        assert abs(orig[i] - result[i]) <= 1, \
            f"Component {i}: expected ~{orig[i]} got {result[i]}"


def test_oklch_round_trip():
    orig = (255, 100, 50)
    c = UColor.rgb(*orig)
    oklch = c.to_oklch()
    c2 = UColor.oklch(*oklch)
    result = c2.to_rgb()
    for i in range(3):
        assert abs(orig[i] - result[i]) <= 2, \
            f"Component {i}: expected ~{orig[i]} got {result[i]}"


def test_css_to_all_formats():
    c = UColor.css("coral")
    assert c.to_rgb() == (255, 127, 80)
    assert c.to_hex() == "#FF7F50"
    assert c.to_hsl() is not None
    assert c.to_oklch() is not None
