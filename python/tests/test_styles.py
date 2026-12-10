import io
import pytest
from ucolor import UColor, ColorMode


@pytest.fixture(autouse=True)
def force_truecolor():
    UColor.force_mode(ColorMode.TRUE_COLOR)
    yield
    UColor.force_mode(ColorMode.AUTO)


def test_bold_contains_bold_code():
    fg = UColor.rgb(255, 0, 0).bold().fg()
    assert "\033[1m" in fg
    assert "\033[38;2;255;0;0m" in fg


def test_italic_contains_code():
    assert "\033[3m" in UColor.rgb(0, 255, 0).italic().fg()


def test_underline_contains_code():
    assert "\033[4m" in UColor.rgb(0, 0, 255).underline().fg()


def test_strikethrough_contains_code():
    assert "\033[9m" in UColor.rgb(0, 0, 255).strikethrough().fg()


def test_dim_contains_code():
    assert "\033[2m" in UColor.rgb(0, 0, 255).dim().fg()


def test_blink_contains_code():
    assert "\033[5m" in UColor.rgb(0, 0, 255).blink().fg()


def test_reverse_contains_code():
    assert "\033[7m" in UColor.rgb(0, 0, 255).reverse().fg()


def test_chaining_styles():
    fg = UColor.rgb(255, 0, 0).bold().underline().fg()
    assert "\033[1m" in fg
    assert "\033[4m" in fg
    assert "\033[38;2;255;0;0m" in fg


def test_wrap_with_style():
    result = UColor.css("red").bold().wrap("ERREUR")
    assert "\033[1m" in result
    assert "\033[38;2;255;0;0m" in result
    assert result.endswith("\033[0m")
    assert "ERREUR" in result


def test_on_background():
    styled = UColor.css("white").on(UColor.css("darkred"))
    result = styled.wrap("X")
    assert "\033[38;2;255;255;255m" in result
    assert "\033[48;2;139;0;0m" in result
    assert result.endswith("\033[0m")


def test_bold_on_background():
    result = UColor.css("white").bold().on(UColor.css("darkred")).wrap("X")
    assert "\033[1m" in result
    assert "\033[38;2;255;255;255m" in result
    assert "\033[48;2;139;0;0m" in result


def test_mode_none_styled():
    UColor.force_mode(ColorMode.NONE)
    result = UColor.css("red").bold().underline().wrap("Hello")
    assert result == "Hello"


def test_print_to_stream():
    buf = io.StringIO()
    UColor.rgb(255, 0, 0).print_to(buf, "test")
    assert "test" in buf.getvalue()


def test_styled_print_to_stream():
    buf = io.StringIO()
    UColor.rgb(255, 0, 0).bold().print_to(buf, "test")
    assert "test" in buf.getvalue()
