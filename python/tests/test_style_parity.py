import io

import pytest

from ucolor import ColorMode, UColor


@pytest.fixture(autouse=True)
def truecolor_mode():
    UColor.forceMode(ColorMode.TRUE_COLOR)
    yield
    UColor.forceMode(ColorMode.TRUE_COLOR)


def test_all_styles_have_java_sgr_codes_and_are_ordered_idempotent():
    color = UColor.rgb(12, 34, 56)
    styles = (
        ("bold", 1), ("dim", 2), ("italic", 3), ("underline", 4),
        ("blink", 5), ("reverse", 7), ("strikethrough", 9),
    )
    for method, code in styles:
        styled = getattr(color, method)()
        assert styled.fg() == f"\x1b[{code}m{color.fg()}"
        assert styled.wrap("x") == f"\x1b[{code}m{color.fg()}x\x1b[0m"
    chain = color.bold().bold().italic().underline().strikethrough().italic()
    assert chain.fg() == f"\x1b[1m\x1b[3m\x1b[4m\x1b[9m{color.fg()}"
    assert chain.toString().endswith("styles=[1, 3, 4, 9])")
    assert color.bold().fg() == f"\x1b[1m{color.fg()}"


def test_background_chain_and_foreground_compositing_use_java_order():
    foreground = UColor.rgb(255, 0, 0)
    background = UColor.rgb(0, 0, 255)
    styled = foreground.bold().on(background).italic()
    expected_prefix = f"\x1b[1m\x1b[3m{foreground.fg()}{background.bg()}"
    assert styled.fg() == expected_prefix
    assert styled.bg() == background.bg()
    assert styled.wrap("text") == expected_prefix + "text\x1b[0m"
    assert styled.wrapBg("text") == expected_prefix + "text\x1b[0m"
    assert foreground.bold().bg() == ""
    assert foreground.bold().on(None).bg() == ""

    translucent = UColor.rgba(255, 0, 0, 128)
    with pytest.raises(RuntimeError):
        translucent.bold().fg()
    rendered = translucent.bold().on(UColor.rgb(255, 255, 255)).wrap("x")
    assert "\x1b[38;2;255;187;187m" in rendered
    assert UColor.strip(rendered) == "x"
    with pytest.raises(RuntimeError):
        UColor.rgb(1, 2, 3).on(UColor.rgba(0, 0, 0, 128)).wrap("x")


def test_none_mode_keeps_colored_and_styled_text_plain():
    UColor.forceMode(ColorMode.NONE)
    color = UColor.rgba(20, 30, 40, 12)
    assert color.bold().wrap("plain") == "plain"
    assert color.bold().on(UColor.rgb(1, 2, 3)).wrapBg("plain") == "plain"
    assert color.bold().fg() == ""


def test_stream_output_methods_and_formatting_match_wrap_behavior():
    color = UColor.rgb(12, 34, 56)
    stream = io.StringIO()
    color.printTo(stream, "direct")
    color.bold().printTo(stream, " styled")
    assert stream.getvalue() == color.wrap("direct") + color.bold().wrap(" styled")

    output = io.StringIO()
    import contextlib
    with contextlib.redirect_stdout(output):
        color.print("P")
        color.println("L")
        color.printf("%s-%d", "F", 7)
        color.bold().println("S")
    assert output.getvalue() == (
        color.wrap("P") + color.wrap("L") + "\n" + color.wrap("F-7")
        + color.bold().wrap("S") + "\n"
    )
