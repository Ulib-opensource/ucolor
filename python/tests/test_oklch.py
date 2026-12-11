import pytest
from ucolor import UColor, ColorMode


@pytest.fixture(autouse=True)
def force_truecolor():
    UColor.force_mode(ColorMode.TRUE_COLOR)
    yield
    UColor.force_mode(ColorMode.AUTO)


def assert_rgb_close(expected, actual, tolerance):
    for i in range(3):
        assert abs(expected[i] - actual[i]) <= tolerance, \
            f"Component {i}: expected {expected[i]} ± {tolerance} got {actual[i]}"


def test_oklch_black():
    assert_rgb_close((0, 0, 0), UColor.oklch(0, 0, 0).to_rgb(), 1)


def test_oklch_white():
    assert_rgb_close((255, 255, 255), UColor.oklch(1, 0, 0).to_rgb(), 1)


def test_oklch_gray_no_chroma():
    rgb = UColor.oklch(0.5, 0, 0).to_rgb()
    assert abs(rgb[0] - rgb[1]) <= 1
    assert abs(rgb[1] - rgb[2]) <= 1


def test_oklch_round_trip():
    orig = (255, 100, 50)
    oklch = UColor.rgb(*orig).to_oklch()
    result = UColor.oklch(*oklch).to_rgb()
    assert_rgb_close(orig, result, 2)


def test_oklch_round_trip_green():
    orig = (0, 200, 100)
    oklch = UColor.rgb(*orig).to_oklch()
    result = UColor.oklch(*oklch).to_rgb()
    assert_rgb_close(orig, result, 2)


def test_oklch_round_trip_blue():
    orig = (50, 50, 200)
    oklch = UColor.rgb(*orig).to_oklch()
    result = UColor.oklch(*oklch).to_rgb()
    assert_rgb_close(orig, result, 2)


def test_rgb_to_oklch_black():
    L, C, h = UColor.rgb(0, 0, 0).to_oklch()
    assert abs(L) <= 0.01
    assert abs(C) <= 0.01


def test_rgb_to_oklch_white():
    L, C, h = UColor.rgb(255, 255, 255).to_oklch()
    assert abs(L - 1) <= 0.01
    assert abs(C) <= 0.01


def test_oklch_hue_cyclic():
    rgb1 = UColor.oklch(0.5, 0.15, 140).to_rgb()
    rgb2 = UColor.oklch(0.5, 0.15, 500).to_rgb()
    assert rgb1 == rgb2
