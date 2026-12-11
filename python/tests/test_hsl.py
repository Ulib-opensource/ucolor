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


def test_hsl_red():
    assert_rgb_close((255, 0, 0), UColor.hsl(0, 100, 50).to_rgb(), 1)


def test_hsl_green():
    assert_rgb_close((0, 255, 0), UColor.hsl(120, 100, 50).to_rgb(), 1)


def test_hsl_blue():
    assert_rgb_close((0, 0, 255), UColor.hsl(240, 100, 50).to_rgb(), 1)


def test_hsl_white():
    assert UColor.hsl(0, 0, 100).to_rgb() == (255, 255, 255)


def test_hsl_black():
    assert UColor.hsl(0, 0, 0).to_rgb() == (0, 0, 0)


def test_hsl_gray():
    assert_rgb_close((128, 128, 128), UColor.hsl(0, 0, 50).to_rgb(), 1)


def test_hsl_360_same_as_0():
    assert UColor.hsl(0, 100, 50).to_rgb() == UColor.hsl(360, 100, 50).to_rgb()


def test_hsl_negative_wraps():
    assert UColor.hsl(330, 100, 50).to_rgb() == UColor.hsl(-30, 100, 50).to_rgb()


def test_rgb_to_hsl_red():
    h, s, l = UColor.rgb(255, 0, 0).to_hsl()
    assert abs(h - 0) <= 0.5
    assert abs(s - 100) <= 0.5
    assert abs(l - 50) <= 0.5


def test_rgb_to_hsl_black():
    h, s, l = UColor.rgb(0, 0, 0).to_hsl()
    assert abs(h) <= 0.1
    assert abs(s) <= 0.1
    assert abs(l) <= 0.1


def test_rgb_to_hsl_white():
    h, s, l = UColor.rgb(255, 255, 255).to_hsl()
    assert abs(h) <= 0.1
    assert abs(s) <= 0.1
    assert abs(l - 100) <= 0.1
