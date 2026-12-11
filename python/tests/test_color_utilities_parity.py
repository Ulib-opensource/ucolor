import pytest

from ucolor import ColorMode, UColor


@pytest.fixture(autouse=True)
def truecolor_mode():
    UColor.forceMode(ColorMode.TRUE_COLOR)
    yield
    UColor.forceMode(ColorMode.TRUE_COLOR)


def test_rgba_full_precision_quantized_views_and_clamping():
    alpha = 0.3141592653589793
    color = UColor.srgb(0.2, 0.3, 0.4, alpha)
    assert color.alpha() == alpha
    assert color.toRgba() == (51, 77, 102, 80)
    assert UColor.rgba(300, -1, 17, 999).toRgba() == (255, 0, 17, 255)
    assert UColor.rgba(300, -1, 17, -1).toRgba() == (255, 0, 17, 0)
    assert UColor.rgba(0, 0, 0, 255).alpha() == 1
    with pytest.raises(TypeError):
        UColor.rgb(1.5, 2, 3)
    with pytest.raises(TypeError):
        UColor.rgb(True, 2, 3)


def test_alpha_overloads_across_all_constructor_families():
    alpha = 0.3141592653589793
    colors = (
        UColor.hsla(20, 50, 50, alpha),
        UColor.srgb(0.2, 0.3, 0.4, alpha),
        UColor.linear_srgb(0.2, 0.3, 0.4, alpha),
        UColor.hwba(20, 10, 10, alpha),
        UColor.oklcha(0.6, 0.1, 20, alpha),
        UColor.oklaba(0.6, 0.1, -0.1, alpha),
        UColor.laba(60, 10, -10, alpha),
        UColor.lcha(60, 10, 20, alpha),
        UColor.cmyka(20, 30, 40, 10, alpha),
        UColor.displayP3(0.2, 0.3, 0.4, alpha),
        UColor.linearDisplayP3(0.2, 0.3, 0.4, alpha),
        UColor.a98Rgb(0.2, 0.3, 0.4, alpha),
        UColor.rec2020(0.2, 0.3, 0.4, alpha),
        UColor.proPhotoRgb(0.2, 0.3, 0.4, alpha),
        UColor.xyzD65(0.2, 0.3, 0.4, alpha),
        UColor.xyzD50(0.2, 0.3, 0.4, alpha),
    )
    assert all(color.alpha() == alpha for color in colors)


def test_to_hex_alpha_string_repr_equality_and_hash_use_full_value():
    red = UColor.hex("#FF000080")
    assert red.toHex() == "#FF0000"
    assert red.toHexWithAlpha() == "#FF000080"
    assert UColor.hex(red.toHexWithAlpha()) == red
    assert UColor.rgb(1, 2, 3) == UColor.srgb(1 / 255, 2 / 255, 3 / 255)
    assert hash(UColor.rgb(1, 2, 3)) == hash(UColor.hex("#010203"))
    assert UColor.rgb(1, 2, 3) != UColor.rgba(1, 2, 3, 254)
    assert UColor.displayP3(0, 1, 0) != UColor.rgb(0, 255, 0)
    assert repr(UColor.rgb(1, 2, 3)) == "UColor(r=1, g=2, b=3)"
    assert UColor.rgb(255, 0, 0).toString() == "UColor(r=255, g=0, b=0)"


def test_composite_uses_linear_light_and_standard_alpha_math():
    red, blue, white, black = (
        UColor.rgb(255, 0, 0), UColor.rgb(0, 0, 255),
        UColor.rgb(255, 255, 255), UColor.rgb(0, 0, 0),
    )
    assert red.compositeOn(blue) == red
    assert UColor.rgba(255, 0, 0, 0).compositeOn(blue) == blue
    assert UColor.rgba(255, 0, 0, 0).compositeOn(UColor.rgba(0, 255, 0, 0)).toRgba() == (0, 0, 0, 0)
    assert UColor.rgba(255, 0, 0, 128).compositeOn(white).toRgba() == (255, 187, 187, 255)
    assert UColor.rgba(0, 0, 255, 128).compositeOn(black).toRgba() == (0, 0, 188, 255)
    with pytest.raises(TypeError):
        red.compositeOn(None)


def test_mix_is_oklab_interpolated_alpha_premultiplied_and_bounded():
    red, blue = UColor.rgb(255, 0, 0), UColor.rgb(0, 0, 255)
    assert red.mix(blue, 0) == red
    assert red.mix(blue, 1) == blue
    midpoint = red.mix(blue, 0.5)
    assert midpoint.to_oklab() == pytest.approx(tuple((a + b) / 2 for a, b in zip(red.to_oklab(), blue.to_oklab())), abs=2e-6)
    assert UColor.rgba(255, 0, 0, 0).mix(blue, 0.5).toRgba() == (0, 0, 255, 128)
    assert UColor.rgba(255, 0, 0, 0).mix(UColor.rgba(0, 255, 0, 0), 0.5).toRgba() == (0, 0, 0, 0)
    for amount in (-0.01, 1.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            red.mix(blue, amount)
    with pytest.raises(TypeError):
        red.mix(None, 0.5)


def test_lighten_darken_saturate_keep_alpha_and_validate_ranges():
    color = UColor.srgb(0.4, 0.3, 0.2, 0.37)
    original = color.to_oklch()
    assert color.lighten(0.1).to_oklch()[0] > original[0]
    assert color.darken(0.1).to_oklch()[0] < original[0]
    assert color.saturate(0.05).to_oklch()[1] > original[1]
    assert color.lighten(0).alpha() == color.alpha()
    assert color.lighten(1).to_oklch()[0] == pytest.approx(1, abs=2e-6)
    assert color.darken(1).to_oklch()[0] == pytest.approx(0, abs=2e-6)
    assert color.saturate(-10).to_oklch()[1] == pytest.approx(0, abs=2e-6)
    for method in (color.lighten, color.darken):
        for amount in (-0.01, 1.01, float("nan")):
            with pytest.raises(ValueError):
                method(amount)
    with pytest.raises(ValueError):
        color.saturate(float("inf"))


def test_wcag_contrast_requires_opaque_and_selects_black_or_white():
    black, white = UColor.rgb(0, 0, 0), UColor.rgb(255, 255, 255)
    gray = UColor.rgb(128, 128, 128)
    assert black.relativeLuminance() == 0
    assert white.relativeLuminance() == pytest.approx(1, abs=1e-9)
    assert black.contrastRatio(white) == pytest.approx(21)
    assert gray.contrastRatio(white) == pytest.approx(3.949439648, abs=1e-8)
    assert white.bestTextColor() == black
    assert black.bestTextColor() == white
    assert UColor.rgb(200, 200, 200).bestTextColor() == black
    assert UColor.rgb(40, 50, 60).bestTextColor() == white
    translucent = UColor.rgba(1, 2, 3, 128)
    with pytest.raises(RuntimeError):
        translucent.relativeLuminance()
    with pytest.raises(RuntimeError):
        translucent.contrastRatio(white)
    with pytest.raises(RuntimeError):
        translucent.bestTextColor()


def test_gradient_and_rainbow_are_inclusive_immutable_and_validate_steps():
    start, end = UColor.rgb(12, 34, 56), UColor.rgb(210, 180, 90)
    singleton = UColor.gradient(start, end, 1)
    assert singleton == (start,)
    gradient = UColor.gradient(start, end, 9)
    assert len(gradient) == 9 and gradient[0] == start and gradient[-1] == end
    with pytest.raises(TypeError):
        gradient[0] = end
    rainbow = UColor.rainbow(24)
    assert len(rainbow) == len(set(rainbow)) == 24
    assert rainbow[0] != rainbow[-1]
    with pytest.raises(TypeError):
        rainbow[0] = start
    for steps in (0, -1):
        with pytest.raises(ValueError):
            UColor.gradient(start, end, steps)
        with pytest.raises(ValueError):
            UColor.rainbow(steps)
    with pytest.raises(TypeError):
        UColor.gradient(None, end, 2)
