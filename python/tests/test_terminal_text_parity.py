import pytest

from ucolor import ColorMode, UColor


@pytest.fixture(autouse=True)
def truecolor_mode():
    UColor.forceMode(ColorMode.TRUE_COLOR)
    yield
    UColor.forceMode(ColorMode.TRUE_COLOR)


def test_strip_removes_all_7bit_and_8bit_ecma48_control_families():
    assert UColor.strip("\x1b[31mplain\x1b[0m") == "plain"
    assert UColor.strip("\u009b31mplain\u009b0m") == "plain"
    assert UColor.strip("\x1b]0;title\x07text") == "text"
    assert UColor.strip("\x1b]8;;https://example.test\x1b\\text\x1b]8;;\x1b\\") == "text"
    assert UColor.strip("\u009d0;title\u009ctext") == "text"
    for prefix in ("P", "X", "^", "_"):
        assert UColor.strip(f"\x1b{prefix}payload\x1b\\text") == "text"
    for prefix in ("\u0090", "\u009e", "\u009f"):
        assert UColor.strip(f"{prefix}payload\u009ctext") == "text"
    assert UColor.strip("\x1b7saved\x1b8") == "saved"
    assert UColor.strip("\x1b(Bdesignation") == "designation"
    assert UColor.strip(None) is None


def test_incomplete_sequences_and_unsafe_standalone_controls_do_not_leak():
    assert UColor.strip("visible\x1b") == "visible"
    assert UColor.strip("visible\x1b[31") == "visible"
    assert UColor.strip("visible\u009b31") == "visible"
    assert UColor.strip("visible\x1b]unfinished OSC") == "visible"
    assert UColor.strip("visible\x1bPlong DCS") == "visible"
    assert UColor.strip("A\x00B\x7fC\n\r\tD\u0085E") == "ABC\n\r\tDE"
    assert UColor.strip("\x00\x1b\u009c\x7f\u0080") == ""


def test_terminal_cell_width_tabs_lines_wide_chars_and_emoji_clusters():
    assert UColor.visibleLength("") == 0
    assert UColor.visibleLength("hello") == 5
    assert UColor.visibleLength("\tX") == 9
    assert UColor.visibleLength("abcd\t") == 8
    assert UColor.visibleLength("1234567\t") == 8
    assert UColor.visibleLength("alpha\nlonger") == 6
    assert UColor.visibleLength("0123456789\n中") == 10
    assert UColor.visibleLength("e\u0301") == 1
    assert UColor.visibleLength("a\u20dd") == 1
    assert UColor.visibleLength("中") == 2
    assert UColor.visibleLength("漢字") == 4
    assert UColor.visibleLength("A\ufe0f") == 2
    assert UColor.visibleLength("❤️") == 2
    assert UColor.visibleLength("👍🏽") == 2
    assert UColor.visibleLength("👩‍💻") == 2
    assert UColor.visibleLength("👨‍👩‍👧‍👦") == 2
    assert UColor.visibleLength("🇫🇷") == 2
    assert UColor.visibleLength("🇦🇧🇨") == 4
    assert UColor.visibleLength("\x1b[31mred\x1b[0m") == 3
    with pytest.raises(TypeError):
        UColor.visibleLength(None)


def test_escape_ansi_turns_controls_visible_and_preserves_newline_tab():
    text = "A\x00B\rC\x1b[31mD\x7fE\u0080F\u009fG"
    assert UColor.escapeAnsi(text) == "A␀B␍C␛[31mD␡E�F�G"
    assert UColor.escapeAnsi("line\n\tindent") == "line\n\tindent"
    with pytest.raises(TypeError):
        UColor.escapeAnsi(None)


def test_osc8_link_escapes_text_rejects_url_controls_and_respects_no_color():
    url = "https://example.test/path?q=a%20b"
    linked = UColor.link("open\x1b[31m docs", url)
    assert linked == f"\x1b]8;;{url}\x1b\\open␛[31m docs\x1b]8;;\x1b\\"
    assert UColor.strip(linked) == "open␛[31m docs"
    UColor.forceMode(ColorMode.NONE)
    assert UColor.link("open\x1b[31m docs", url) == "open␛[31m docs"
    for bad_url in ("https://x\n.example", "https://x\x7f.example", "https://x\u0085.example"):
        with pytest.raises(ValueError):
            UColor.link("text", bad_url)
    with pytest.raises(TypeError):
        UColor.link(None, url)
    with pytest.raises(TypeError):
        UColor.link("text", None)
