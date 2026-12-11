import pytest
from ucolor import UColor, ColorMode
from ucolor.css_colors import size


@pytest.fixture(autouse=True)
def force_truecolor():
    UColor.force_mode(ColorMode.TRUE_COLOR)
    yield
    UColor.force_mode(ColorMode.AUTO)


def test_color_count():
    assert size() == 148


def test_red():
    assert UColor.css("red").to_rgb() == (255, 0, 0)


def test_blue():
    assert UColor.css("blue").to_rgb() == (0, 0, 255)


def test_lime():
    assert UColor.css("lime").to_rgb() == (0, 255, 0)


def test_coral():
    assert UColor.css("coral").to_rgb() == (255, 127, 80)


def test_rebeccapurple():
    assert UColor.css("rebeccapurple").to_rgb() == (102, 51, 153)


def test_black():
    assert UColor.css("black").to_rgb() == (0, 0, 0)


def test_white():
    assert UColor.css("white").to_rgb() == (255, 255, 255)


def test_midnightblue():
    assert UColor.css("midnightblue").to_rgb() == (25, 25, 112)


def test_gold():
    assert UColor.css("gold").to_rgb() == (255, 215, 0)


def test_teal():
    assert UColor.css("teal").to_rgb() == (0, 128, 128)


def test_case_insensitive():
    assert UColor.css("coral").to_rgb() == UColor.css("CORAL").to_rgb()
    assert UColor.css("coral").to_rgb() == UColor.css("Coral").to_rgb()


def test_unknown_color_throws():
    with pytest.raises(ValueError):
        UColor.css("blurple")


def test_unknown_color_message():
    with pytest.raises(ValueError, match="pasunecouleur"):
        UColor.css("pasunecouleur")
