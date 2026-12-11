import pytest
from ucolor import UColor, ColorMode


@pytest.fixture(autouse=True)
def force_truecolor():
    UColor.force_mode(ColorMode.TRUE_COLOR)
    yield
    UColor.force_mode(ColorMode.AUTO)


# ── Factory: rgb ──

def test_rgb_basic():
    assert UColor.rgb(255, 100, 50).to_rgb() == (255, 100, 50)


def test_rgb_clamping():
    assert UColor.rgb(300, -10, 50).to_rgb() == (255, 0, 50)


# ── Factory: hex ──

def test_hex_full():
    assert UColor.hex("#FF6432").to_rgb() == (255, 100, 50)


def test_hex_no_hash():
    assert UColor.hex("FF6432").to_rgb() == (255, 100, 50)


def test_hex_shorthand():
    assert UColor.hex("#F00").to_rgb() == (255, 0, 0)


def test_hex_shorthand_no_hash():
    assert UColor.hex("F00").to_rgb() == (255, 0, 0)


def test_hex_case_insensitive():
    assert UColor.hex("ff6432").to_rgb() == (255, 100, 50)


def test_hex_invalid_chars():
    with pytest.raises(ValueError):
        UColor.hex("GGG")


def test_hex_alpha_shorthand_is_supported():
    assert UColor.hex("#1234").to_rgba() == (17, 34, 51, 68)


def test_hex_invalid_length():
    with pytest.raises(ValueError):
        UColor.hex("#12345")


def test_hex_black_short():
    assert UColor.hex("#000").to_rgb() == (0, 0, 0)


def test_hex_white_short():
    assert UColor.hex("fff").to_rgb() == (255, 255, 255)


# ── ANSI sequences ──

def test_fg_sequence():
    assert UColor.rgb(255, 0, 0).fg() == "\033[38;2;255;0;0m"


def test_bg_sequence():
    assert UColor.rgb(255, 0, 0).bg() == "\033[48;2;255;0;0m"


def test_wrap_sequence():
    assert UColor.rgb(255, 0, 0).wrap("X") == "\033[38;2;255;0;0mX\033[0m"


def test_wrap_bg_sequence():
    assert UColor.rgb(255, 0, 0).wrap_bg("X") == "\033[48;2;255;0;0mX\033[0m"


def test_reset():
    assert UColor.reset() == "\033[0m"


# ── Strip ──

def test_strip_ansi():
    assert UColor.strip("\033[31mHello\033[0m") == "Hello"


def test_strip_none():
    assert UColor.strip(None) is None


def test_strip_no_ansi():
    assert UColor.strip("Hello") == "Hello"


# ── Mode NONE ──

def test_mode_none_produces_plain_text():
    UColor.force_mode(ColorMode.NONE)
    c = UColor.rgb(255, 0, 0)
    assert c.fg() == ""
    assert c.bg() == ""
    assert c.wrap("Hello") == "Hello"


# ── repr / equals / hash ──

def test_repr_format():
    assert repr(UColor.rgb(255, 100, 50)) == "UColor(r=255, g=100, b=50)"


def test_equals_and_hash():
    a = UColor.rgb(255, 100, 50)
    b = UColor.hex("#FF6432")
    assert a == b
    assert hash(a) == hash(b)


# ── Conversion toHex ──

def test_to_hex():
    assert UColor.rgb(255, 100, 50).to_hex() == "#FF6432"
