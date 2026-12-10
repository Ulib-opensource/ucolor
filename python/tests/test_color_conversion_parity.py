import math
import random

import pytest

from ucolor import (
    ColorSpace,
    DisplayP3ColorSpace,
    ICCProfile,
    LinearDisplayP3ColorSpace,
    LinearSRGBColorSpace,
    SRGBColorSpace,
    UColor,
    XYZD50ColorSpace,
)


def assert_close_tuple(expected, actual, tolerance, message=""):
    assert len(expected) == len(actual), message
    for index, (left, right) in enumerate(zip(expected, actual)):
        assert right == pytest.approx(left, abs=tolerance), f"{message} channel {index}"


def test_reference_rgb_primary_and_white_xyz_d65_values():
    assert UColor.rgb(0, 0, 0).to_xyz_d65() == (0.0, 0.0, 0.0)
    assert UColor.rgb(255, 0, 0).to_xyz_d65() == pytest.approx((0.4123907993, 0.2126390059, 0.0193308187), abs=1e-10)
    assert UColor.rgb(255, 255, 255).to_xyz_d65() == pytest.approx((0.9504559271, 1.0000000001, 1.0890577509), abs=1e-9)


def test_deterministic_rgb_profile_roundtrips_preserve_double_coordinates():
    rng = random.Random(0x5EEDC0DE)
    for _ in range(96):
        sample = tuple(0.02 + 0.96 * rng.random() for _ in range(3))
        color = UColor.srgb(*sample)
        assert_close_tuple(sample, color.to_srgb(), 2e-7, "sRGB")
        assert_close_tuple(sample, UColor.linear_srgb(*color.to_linear_srgb()).to_srgb(), 2e-7, "sRGB linear")
        assert_close_tuple(sample, UColor.display_p3(*sample).to_display_p3(), 2e-6, "Display-P3")
        assert_close_tuple(sample, UColor.linear_display_p3(*sample).to_linear_display_p3(), 2e-6, "linear Display-P3")
        assert_close_tuple(sample, UColor.a98_rgb(*sample).to_a98_rgb(), 4e-5, "A98-RGB")
        assert_close_tuple(sample, UColor.rec2020(*sample).to_rec2020(), 4e-5, "Rec. 2020")
        assert_close_tuple(sample, UColor.prophoto_rgb(*sample).to_prophoto_rgb(), 4e-5, "ProPhoto RGB")


def test_extended_gamut_coordinates_and_alpha_are_not_silently_clipped():
    cases = [
        (UColor.srgb(1.2, -0.1, 0.5), "to_srgb", (1.2, -0.1, 0.5), 2e-7),
        (UColor.linear_srgb(1.2, -0.1, 0.5), "to_linear_srgb", (1.2, -0.1, 0.5), 2e-7),
        (UColor.display_p3(-0.2, 0.3, 1.1), "to_display_p3", (-0.2, 0.3, 1.1), 2e-6),
        (UColor.a98_rgb(-0.1, 0.7, 1.1), "to_a98_rgb", (-0.1, 0.7, 1.1), 4e-5),
        (UColor.rec2020(-0.1, 0.7, 1.1), "to_rec2020", (-0.1, 0.7, 1.1), 4e-5),
        (UColor.prophoto_rgb(-0.05, 0.3, 1.2), "to_prophoto_rgb", (-0.05, 0.3, 1.2), 4e-5),
    ]
    for color, getter, expected, tolerance in cases:
        assert_close_tuple(expected, getattr(color, getter)(), tolerance, getter)
        assert all(0 <= channel <= 255 for channel in color.to_rgb())
    assert UColor.srgb(0.2, 0.3, 0.4, 0.123456789).alpha() == pytest.approx(0.123456789, abs=0)
    assert UColor.srgb(0, 0, 0, -1).alpha() == 0
    assert UColor.srgb(0, 0, 0, 2).alpha() == 1


def test_d50_adaptation_lab_lch_oklab_and_oklch_are_invertible():
    rng = random.Random(0xC0104B1E)
    for _ in range(64):
        xyz = tuple(rng.random() for _ in range(3))
        d65 = UColor.xyz_d65(*xyz)
        assert d65.to_xyz_d65() == xyz
        assert UColor.xyz_d50(*d65.to_xyz_d50()).to_xyz_d65() == pytest.approx(xyz, abs=3e-6)
        assert UColor.xyz_d50(*xyz).to_xyz_d50() == pytest.approx(xyz, abs=3e-6)
        lab = d65.to_lab()
        assert_close_tuple(lab, UColor.lab(*lab).to_lab(), 2e-4, "Lab")
        lch = d65.to_lch()
        lch_round_trip = UColor.lch(*lch).to_lch()
        assert lch_round_trip[:2] == pytest.approx(lch[:2], abs=2e-4)
        if lch[1] > 1e-8:
            assert ((lch_round_trip[2] - lch[2] + 180) % 360 - 180) == pytest.approx(0, abs=1e-3)
        oklab = d65.to_oklab()
        assert_close_tuple(oklab, UColor.oklab(*oklab).to_oklab(), 2e-6, "OKLab")
        oklch = d65.to_oklch()
        oklch_round_trip = UColor.oklch(*oklch).to_oklch()
        assert oklch_round_trip[:2] == pytest.approx(oklch[:2], abs=2e-6)
        if oklch[1] > 1e-8:
            assert ((oklch_round_trip[2] - oklch[2] + 180) % 360 - 180) == pytest.approx(0, abs=1e-3)


def test_hsl_and_generic_cmyk_roundtrip_boundaries():
    rng = random.Random(0x48534C4B)
    for _ in range(64):
        hsl = (rng.random() * 720 - 180, 1 + rng.random() * 98, 1 + rng.random() * 98)
        color = UColor.hsl(*hsl)
        recovered = color.to_hsl()
        assert ((recovered[0] - hsl[0] + 180) % 360 - 180) == pytest.approx(0, abs=1e-6)
        assert recovered[1:] == pytest.approx(hsl[1:], abs=2e-7)
        assert color.to_srgb() == pytest.approx(UColor.hsl(*recovered).to_srgb(), abs=2e-7)
    assert UColor.rgb(0, 0, 0).to_cmyk() == pytest.approx((0, 0, 0, 100))
    assert UColor.rgb(255, 0, 0).to_cmyk() == pytest.approx((0, 100, 100, 0))
    assert UColor.rgb(0, 255, 0).to_cmyk() == pytest.approx((100, 0, 100, 0))
    assert UColor.rgb(0, 0, 255).to_cmyk() == pytest.approx((100, 100, 0, 0))
    assert UColor.cmyk(100, 50, 0, 0).to_rgb() == (0, 128, 255)
    assert UColor.cmyk(100, 50, 0, 0,).alpha() == 1
    assert UColor.cmyk(120, -10, 0, 0).to_rgb() == (0, 255, 255)


class OffsetColorSpace(ColorSpace):
    def __init__(self):
        super().__init__(3, "test-offset")

    def to_xyz_d50(self, components):
        return components[0] + 0.1, components[1] + 0.2, components[2] + 0.3

    def from_xyz_d50(self, xyz):
        return xyz[0] - 0.1, xyz[1] - 0.2, xyz[2] - 0.3


class InvalidColorSpace(ColorSpace):
    def __init__(self, result):
        super().__init__(1, "invalid")
        self.result = result

    def to_xyz_d50(self, components):
        return self.result

    def from_xyz_d50(self, xyz):
        return (float("nan"),)


def test_color_space_extension_protocol_and_builtin_profiles_roundtrip():
    spaces = (SRGBColorSpace(), LinearSRGBColorSpace(), DisplayP3ColorSpace(), LinearDisplayP3ColorSpace(), XYZD50ColorSpace())
    source = UColor.rgb(73, 126, 201)
    for space in spaces:
        native = source.to_color_space(space)
        result = UColor.from_color_space(space, native, 0.37)
        assert result.to_color_space(space) == pytest.approx(native, abs=3e-5)
        assert result.alpha() == pytest.approx(0.37)
    custom = OffsetColorSpace()
    values = [0.2, 0.4, 0.6]
    result = UColor.fromColorSpace(custom, values, 0.625)
    values[0] = 0.9
    assert result.alpha() == pytest.approx(0.625)
    assert result.toColorSpace(custom) == pytest.approx((0.2, 0.4, 0.6))


def test_invalid_factory_values_profiles_and_color_spaces_fail_clearly():
    for factory in (
        lambda: UColor.srgb(float("nan"), 0, 0),
        lambda: UColor.linear_srgb(0, float("inf"), 0),
        lambda: UColor.display_p3(0, 0, float("-inf")),
        lambda: UColor.rec2020(float("nan"), 0, 0),
        lambda: UColor.prophoto_rgb(0, float("inf"), 0),
        lambda: UColor.xyz_d65(0, 0, float("nan")),
        lambda: UColor.lab(float("nan"), 0, 0),
        lambda: UColor.lch(50, -1, 0),
        lambda: UColor.oklch(0.5, -1, 0),
        lambda: UColor.cmyk(0, float("inf"), 0, 0),
        lambda: UColor.srgb(0, 0, 0, float("nan")),
    ):
        with pytest.raises(ValueError):
            factory()
    with pytest.raises(TypeError):
        UColor.from_color_space(None, (0, 0, 0))
    with pytest.raises(ValueError):
        UColor.from_color_space(SRGBColorSpace(), (1, 2))
    with pytest.raises(ValueError):
        UColor.from_color_space(InvalidColorSpace((0, 0)), (0,))
    with pytest.raises(ValueError):
        UColor.rgb(1, 2, 3).to_color_space(InvalidColorSpace((0, 0, 0)))
    with pytest.raises(TypeError):
        UColor.rgb(1, 2, 3).to_color_space(None)
    with pytest.raises(TypeError):
        UColor.cmyk(0, 0, 0, 0, object())
    with pytest.raises(TypeError):
        UColor.rgb(1, 2, 3).to_cmyk(object())


def test_optional_icc_profile_roundtrip_with_pillow_srgb_profile():
    ImageCms = pytest.importorskip("PIL.ImageCms")
    profile_bytes = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    profile = ICCProfile(profile_bytes)
    original = UColor.fromICCProfile(profile, [0.2, 0.4, 0.6], 0.8)
    assert original.alpha() == pytest.approx(0.8)
    assert original.toICCProfile(profile) == pytest.approx((0.2, 0.4, 0.6), abs=1 / 255)
    with pytest.raises(ValueError, match="four-component CMYK"):
        UColor.cmyk(0, 100, 100, 0, profile)
    with pytest.raises(ValueError, match="four-component CMYK"):
        UColor.rgb(1, 2, 3).to_cmyk(profile)
