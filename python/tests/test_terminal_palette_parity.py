import pytest

from ucolor import ColorMode, TerminalPalette, UColor
from ucolor.color_mode import detect_mode
from ucolor.color_convert import standard_xterm256_palette_copy


@pytest.fixture(autouse=True)
def reset_terminal():
    UColor.forceMode(ColorMode.TRUE_COLOR)
    UColor.resetTerminalPalette()
    yield
    UColor.forceMode(ColorMode.TRUE_COLOR)
    UColor.resetTerminalPalette()


def unique_ansi16():
    return [[index * 17, (15 - index) * 17, (index * 37) & 255] for index in range(16)]


def unique_256():
    return [[0, 1, index] for index in range(256)]


def test_environment_detection_matches_no_color_force_color_and_capability_rules():
    assert detect_mode(False, {}) is ColorMode.NONE
    assert detect_mode(False, {"TERM": "xterm-256color"}) is ColorMode.NONE
    assert detect_mode(True, {}) is ColorMode.COLORS_16
    assert detect_mode(True, {"TERM": "dumb"}) is ColorMode.NONE
    assert detect_mode(True, {"TERM": "dumb", "COLORTERM": "truecolor"}) is ColorMode.NONE
    assert detect_mode(True, {"COLORTERM": "TrUeCoLoR"}) is ColorMode.TRUE_COLOR
    assert detect_mode(True, {"COLORTERM": "24BIT"}) is ColorMode.TRUE_COLOR
    assert detect_mode(True, {"TERM": "XTERM-256COLOR"}) is ColorMode.COLORS_256
    assert detect_mode(True, {"TERM": "vt100"}) is ColorMode.COLORS_16
    assert detect_mode(True, {"NO_COLOR": "1", "FORCE_COLOR": "3"}) is ColorMode.NONE
    assert detect_mode(True, {"NO_COLOR": " ", "FORCE_COLOR": "3"}) is ColorMode.NONE
    assert detect_mode(True, {"NO_COLOR": "", "FORCE_COLOR": "1"}) is ColorMode.COLORS_16
    for value, expected in (
        ("0", ColorMode.NONE), ("false", ColorMode.NONE), ("OFF", ColorMode.NONE),
        ("never", ColorMode.NONE), (" 1 ", ColorMode.COLORS_16),
        ("2", ColorMode.COLORS_256), ("3", ColorMode.TRUE_COLOR),
        ("anything-else", ColorMode.TRUE_COLOR),
    ):
        assert detect_mode(False, {"FORCE_COLOR": value}) is expected
    assert detect_mode(False, {"FORCE_COLOR": None}) is ColorMode.TRUE_COLOR
    with pytest.raises(TypeError):
        detect_mode(True, None)


def test_forced_modes_report_support_and_truecolor_sequences_exactly():
    color = UColor.rgb(12, 34, 56)
    UColor.forceMode(ColorMode.TRUE_COLOR)
    assert UColor.isSupported() and UColor.is24BitSupported()
    assert color.fg() == "\x1b[38;2;12;34;56m"
    assert color.bg() == "\x1b[48;2;12;34;56m"
    assert color.wrap("X") == "\x1b[38;2;12;34;56mX\x1b[0m"
    assert color.wrapBg("X") == "\x1b[48;2;12;34;56mX\x1b[0m"
    for mode in (ColorMode.COLORS_16, ColorMode.COLORS_256):
        UColor.forceMode(mode)
        assert UColor.isSupported() and not UColor.is24BitSupported()
    UColor.forceMode(ColorMode.NONE)
    assert not UColor.isSupported() and not UColor.is24BitSupported()
    assert color.fg() == color.bg() == ""
    assert color.wrap("plain") == color.wrapBg("plain") == "plain"
    with pytest.raises(TypeError):
        UColor.forceMode(None)


def test_all_ansi16_palette_entries_map_to_foreground_and_background_codes():
    colors = unique_ansi16()
    UColor.setTerminalPalette(TerminalPalette.ansi16(colors))
    UColor.forceMode(ColorMode.COLORS_16)
    for index, (red, green, blue) in enumerate(colors):
        color = UColor.rgb(red, green, blue)
        foreground = 30 + index if index < 8 else 90 + index - 8
        background = 40 + index if index < 8 else 100 + index - 8
        assert color.fg() == f"\x1b[{foreground}m"
        assert color.bg() == f"\x1b[{background}m"


def test_all_256_custom_palette_entries_select_the_exact_indices():
    colors = unique_256()
    UColor.setTerminalPalette(TerminalPalette.colors256(colors))
    UColor.forceMode(ColorMode.COLORS_256)
    for index, (red, green, blue) in enumerate(colors):
        color = UColor.rgb(red, green, blue)
        assert color.fg() == f"\x1b[38;5;{index}m"
        assert color.bg() == f"\x1b[48;5;{index}m"


def test_palette_input_is_deep_copied_validated_and_deterministic_for_ties():
    ansi16, colors256 = unique_ansi16(), unique_256()
    expected16, expected256 = ansi16[4][:], colors256[42][:]
    palette = TerminalPalette.of(ansi16, colors256)
    ansi16[4][0] = 255
    ansi16[5] = None
    colors256[42][2] = 0
    colors256[43] = None
    UColor.setTerminalPalette(palette)
    UColor.forceMode(ColorMode.COLORS_16)
    assert UColor.rgb(*expected16).fg() == "\x1b[34m"
    UColor.forceMode(ColorMode.COLORS_256)
    assert UColor.rgb(*expected256).fg() == "\x1b[38;5;42m"
    assert len(UColor.getTerminalPalette().colors_256) == 256

    for factory, table in (
        (TerminalPalette.ansi16, [[0, 0, 0]] * 15),
        (TerminalPalette.colors256, [[0, 0, 0]] * 255),
        (TerminalPalette.ansi16, [[0, 0]] + [[0, 0, 0]] * 15),
        (TerminalPalette.colors256, [[0, 0, 256]] + [[0, 0, 0]] * 255),
        (TerminalPalette.ansi16, [[0, 0, 0], None] + [[0, 0, 0]] * 14),
    ):
        with pytest.raises((TypeError, ValueError)):
            factory(table)
    with pytest.raises(TypeError):
        TerminalPalette.of(None, unique_256())
    with pytest.raises(TypeError):
        UColor.setTerminalPalette(None)
    duplicate = TerminalPalette.of([[0, 0, 0]] * 16, [[0, 0, 0]] * 256)
    UColor.setTerminalPalette(duplicate)
    UColor.forceMode(ColorMode.COLORS_256)
    assert UColor.rgb(0, 0, 0).fg() == "\x1b[38;5;0m"


def test_standard_xterm_color_cube_and_gray_ramp_are_complete():
    palette = standard_xterm256_palette_copy()
    assert len(palette) == 256
    assert palette[16] == (0, 0, 0)
    assert palette[21] == (0, 0, 255)
    assert palette[196] == (255, 0, 0)
    assert palette[231] == (255, 255, 255)
    assert palette[232] == (8, 8, 8)
    assert palette[255] == (238, 238, 238)
    UColor.forceMode(ColorMode.COLORS_256)
    assert UColor.rgb(128, 128, 128).fg() == "\x1b[38;5;244m"


def test_transparency_blocks_ansi_but_no_color_mode_remains_plain():
    translucent = UColor.rgba(20, 30, 40, 254)
    for mode in (ColorMode.TRUE_COLOR, ColorMode.COLORS_256, ColorMode.COLORS_16):
        UColor.forceMode(mode)
        with pytest.raises(RuntimeError):
            translucent.fg()
        with pytest.raises(RuntimeError):
            translucent.bg()
        with pytest.raises(RuntimeError):
            translucent.wrap("x")
        with pytest.raises(RuntimeError):
            translucent.wrapBg("x")
    UColor.forceMode(ColorMode.NONE)
    assert translucent.fg() == translucent.bg() == ""
    assert translucent.wrap("plain") == translucent.wrapBg("plain") == "plain"
