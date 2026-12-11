import pytest

import ucolor
from ucolor import (
    ColorMode,
    ColorSpace,
    DisplayP3ColorSpace,
    ICCProfile,
    LinearDisplayP3ColorSpace,
    LinearSRGBColorSpace,
    SRGBColorSpace,
    StyledColor,
    TerminalPalette,
    UColor,
    XYZD50ColorSpace,
)


def test_public_exports_cover_python_api_and_java_public_types():
    expected_exports = {
        "ColorMode", "ColorSpace", "DisplayP3ColorSpace", "ICCProfile",
        "LinearDisplayP3ColorSpace", "LinearSRGBColorSpace", "SRGBColorSpace",
        "StyledColor", "TerminalPalette", "UColor", "XYZD50ColorSpace",
    }
    assert set(ucolor.__all__) == expected_exports
    assert all(hasattr(ucolor, symbol) for symbol in expected_exports)
    assert ColorMode.AUTO.name == "AUTO"
    assert ColorMode.NONE.name == "NONE"
    assert ColorMode.COLORS_16.name == "COLORS_16"
    assert ColorMode.COLORS_256.name == "COLORS_256"
    assert ColorMode.TRUE_COLOR.name == "TRUE_COLOR"


def test_java_factory_and_conversion_method_names_are_preserved():
    assert UColor.rgb(12, 34, 56).toRgb() == (12, 34, 56)
    assert UColor.rgba(12, 34, 56, 78).toRgba() == (12, 34, 56, 78)
    assert UColor.hex("#123456").toRgb() == (18, 52, 86)
    assert UColor.css("RebeccaPurple") == UColor.css("rebeccapurple")
    assert UColor.srgb(0.2, 0.3, 0.4).toSrgb() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.linearSrgb(0.2, 0.3, 0.4).toLinearSrgb() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.displayP3(0.2, 0.3, 0.4).toDisplayP3() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.linearDisplayP3(0.2, 0.3, 0.4).toLinearDisplayP3() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.a98Rgb(0.2, 0.3, 0.4).toA98Rgb() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.proPhotoRgb(0.2, 0.3, 0.4).toProPhotoRgb() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.xyzD65(0.2, 0.3, 0.4).toXyzD65() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.xyzD50(0.2, 0.3, 0.4).toXyzD50() == pytest.approx((0.2, 0.3, 0.4))
    assert UColor.lab(50, 10, -20).toLab() == pytest.approx((50, 10, -20), abs=3e-5)
    assert UColor.oklab(0.5, 0.1, -0.1).toOklab() == pytest.approx((0.5, 0.1, -0.1))
    assert UColor.cmyk(0, 100, 100, 0).toCmyk() == pytest.approx((0, 100, 100, 0))

    color = UColor.rgb(1, 2, 3)
    assert color.toRgb() == color.to_rgb()
    assert color.toRgba() == color.to_rgba()
    assert color.alpha() == 1
    assert color.toHex() == color.to_hex()
    assert color.toHexWithAlpha() == color.to_hex_with_alpha()
    assert color.toSrgb() == color.to_srgb()
    assert color.toLinearSrgb() == color.to_linear_srgb()
    assert color.toXyzD65() == color.to_xyz_d65()
    assert color.toXyzD50() == color.to_xyz_d50()
    assert color.toHsl() == color.to_hsl()
    assert color.toLinearDisplayP3() == color.to_linear_display_p3()
    assert color.toDisplayP3() == color.to_display_p3()
    assert color.toA98Rgb() == color.to_a98_rgb()
    assert color.toRec2020() == color.to_rec2020()
    assert color.toProPhotoRgb() == color.to_prophoto_rgb()
    assert color.toOklab() == color.to_oklab()
    assert color.toOklch() == color.to_oklch()
    assert color.toLab() == color.to_lab()
    assert color.toLch() == color.to_lch()
    assert color.toCmyk() == color.to_cmyk()
    assert color.compositeOn(color) == color.composite_on(color)
    assert color.relativeLuminance() == color.relative_luminance()
    assert color.contrastRatio(color) == color.contrast_ratio(color)
    assert color.bestTextColor() == color.best_text_color()
    assert color.wrapBg("x") == color.wrap_bg("x")
    assert color.toString() == str(color)
    assert UColor.rainbow(3) == UColor.rainbow(3)
    assert UColor.gradient(color, color, 2) == UColor.gradient(color, color, 2)
    assert UColor.visibleLength("abc") == UColor.visible_length("abc")
    assert UColor.escapeAnsi("abc") == UColor.escape_ansi("abc")
    assert UColor.strip("plain") == "plain"
    assert UColor.reset() == "\x1b[0m"


def test_terminal_palette_and_color_space_adapters_are_usable():
    assert isinstance(TerminalPalette.standard(), TerminalPalette)
    assert isinstance(TerminalPalette.ansi16([[0, 0, 0]] * 16), TerminalPalette)
    assert isinstance(TerminalPalette.colors256([[0, 0, 0]] * 256), TerminalPalette)
    assert isinstance(TerminalPalette.of([[0, 0, 0]] * 16, [[0, 0, 0]] * 256), TerminalPalette)
    assert isinstance(SRGBColorSpace(), ColorSpace)
    assert isinstance(LinearSRGBColorSpace(), ColorSpace)
    assert isinstance(DisplayP3ColorSpace(), ColorSpace)
    assert isinstance(LinearDisplayP3ColorSpace(), ColorSpace)
    assert isinstance(XYZD50ColorSpace(), ColorSpace)
    assert StyledColor.__dataclass_params__.frozen
    assert ICCProfile.__name__ == "ICCProfile"
