import pytest

from ucolor import UColor
from ucolor.css_colors import names, size


CSS_COLOR_CATALOG = """
aliceblue=F0F8FF
antiquewhite=FAEBD7
aqua=00FFFF
aquamarine=7FFFD4
azure=F0FFFF
beige=F5F5DC
bisque=FFE4C4
black=000000
blanchedalmond=FFEBCD
blue=0000FF
blueviolet=8A2BE2
brown=A52A2A
burlywood=DEB887
cadetblue=5F9EA0
chartreuse=7FFF00
chocolate=D2691E
coral=FF7F50
cornflowerblue=6495ED
cornsilk=FFF8DC
crimson=DC143C
cyan=00FFFF
darkblue=00008B
darkcyan=008B8B
darkgoldenrod=B8860B
darkgray=A9A9A9
darkgreen=006400
darkgrey=A9A9A9
darkkhaki=BDB76B
darkmagenta=8B008B
darkolivegreen=556B2F
darkorange=FF8C00
darkorchid=9932CC
darkred=8B0000
darksalmon=E9967A
darkseagreen=8FBC8F
darkslateblue=483D8B
darkslategray=2F4F4F
darkslategrey=2F4F4F
darkturquoise=00CED1
darkviolet=9400D3
deeppink=FF1493
deepskyblue=00BFFF
dimgray=696969
dimgrey=696969
dodgerblue=1E90FF
firebrick=B22222
floralwhite=FFFAF0
forestgreen=228B22
fuchsia=FF00FF
gainsboro=DCDCDC
ghostwhite=F8F8FF
gold=FFD700
goldenrod=DAA520
gray=808080
green=008000
greenyellow=ADFF2F
grey=808080
honeydew=F0FFF0
hotpink=FF69B4
indianred=CD5C5C
indigo=4B0082
ivory=FFFFF0
khaki=F0E68C
lavender=E6E6FA
lavenderblush=FFF0F5
lawngreen=7CFC00
lemonchiffon=FFFACD
lightblue=ADD8E6
lightcoral=F08080
lightcyan=E0FFFF
lightgoldenrodyellow=FAFAD2
lightgray=D3D3D3
lightgreen=90EE90
lightgrey=D3D3D3
lightpink=FFB6C1
lightsalmon=FFA07A
lightseagreen=20B2AA
lightskyblue=87CEFA
lightslategray=778899
lightslategrey=778899
lightsteelblue=B0C4DE
lightyellow=FFFFE0
lime=00FF00
limegreen=32CD32
linen=FAF0E6
magenta=FF00FF
maroon=800000
mediumaquamarine=66CDAA
mediumblue=0000CD
mediumorchid=BA55D3
mediumpurple=9370DB
mediumseagreen=3CB371
mediumslateblue=7B68EE
mediumspringgreen=00FA9A
mediumturquoise=48D1CC
mediumvioletred=C71585
midnightblue=191970
mintcream=F5FFFA
mistyrose=FFE4E1
moccasin=FFE4B5
navajowhite=FFDEAD
navy=000080
oldlace=FDF5E6
olive=808000
olivedrab=6B8E23
orange=FFA500
orangered=FF4500
orchid=DA70D6
palegoldenrod=EEE8AA
palegreen=98FB98
paleturquoise=AFEEEE
palevioletred=DB7093
papayawhip=FFEFD5
peachpuff=FFDAB9
peru=CD853F
pink=FFC0CB
plum=DDA0DD
powderblue=B0E0E6
purple=800080
rebeccapurple=663399
red=FF0000
rosybrown=BC8F8F
royalblue=4169E1
saddlebrown=8B4513
salmon=FA8072
sandybrown=F4A460
seagreen=2E8B57
seashell=FFF5EE
sienna=A0522D
silver=C0C0C0
skyblue=87CEEB
slateblue=6A5ACD
slategray=708090
slategrey=708090
snow=FFFAFA
springgreen=00FF7F
steelblue=4682B4
tan=D2B48C
teal=008080
thistle=D8BFD8
tomato=FF6347
turquoise=40E0D0
violet=EE82EE
wheat=F5DEB3
white=FFFFFF
whitesmoke=F5F5F5
yellow=FFFF00
yellowgreen=9ACD32
"""


def test_complete_css_named_color_catalog_and_immutable_names():
    expected = {}
    for row in CSS_COLOR_CATALOG.splitlines():
        if not row.strip():
            continue
        name, hex_value = row.split("=")
        expected[name] = hex_value
        assert UColor.css(name).to_hex() == f"#{hex_value}"
        assert UColor.css(name.upper()).to_hex() == f"#{hex_value}"
    assert len(expected) == 148
    assert size() == 148
    assert set(names()) == set(expected)
    assert isinstance(names(), frozenset)


@pytest.mark.parametrize(
    ("text", "rgba"),
    [
        ("#abc", (170, 187, 204, 255)),
        ("#abcd", (170, 187, 204, 221)),
        ("#AABBCC", (170, 187, 204, 255)),
        ("#aabbcc80", (170, 187, 204, 128)),
        ("rgb(255 0 128 / 50%)", (255, 0, 128, 128)),
        ("rgba(0, 255, 0, 0.25)", (0, 255, 0, 64)),
        ("hsla(-360 100% 50% / 50%)", (255, 0, 0, 128)),
        ("transparent", (0, 0, 0, 0)),
    ],
)
def test_css_hex_rgb_hsl_and_transparency_forms(text, rgba):
    assert UColor.css(text).to_rgba() == rgba


def test_css_rgb_preserves_fractional_channels_and_clamps_only_the_encoded_view():
    color = UColor.css("rgb(127.5 10.25 20.5 / 10%)")
    assert color.to_srgb() == pytest.approx((127.5 / 255, 10.25 / 255, 20.5 / 255), abs=1e-7)
    assert color.alpha() == pytest.approx(0.1)
    assert UColor.css("rgb(-10 300 999 / 150%)").to_rgba() == (0, 255, 255, 255)
    assert UColor.css("rgb(none none none / none)").to_rgba() == (0, 0, 0, 0)


def test_hsl_angle_units_clamping_and_hwb_grayscale_fallback():
    cyan = UColor.css("hsl(180deg 100% 50%)").to_rgb()
    for expression in ("200grad", "3.141592653589793rad", "0.5turn"):
        assert UColor.css(f"hsl({expression} 100% 50%)").to_rgb() == cyan
    assert UColor.css("hsl(720 100% 50%)").to_rgb() == UColor.css("hsl(0 100% 50%)").to_rgb()
    assert UColor.css("hsl(0 100% 150%)").to_rgb() == (255, 255, 255)
    assert UColor.css("hsl(0 100% -50%)").to_rgb() == (0, 0, 0)
    assert UColor.css("hwb(0 20% 20%)").to_srgb() == pytest.approx((0.8, 0.2, 0.2), abs=1e-8)
    assert UColor.css("hwb(120 20% 80%)").to_srgb() == pytest.approx((0.2, 0.2, 0.2), abs=1e-8)
    assert UColor.css("hwb(0 100% 0%)").to_rgb() == (255, 255, 255)


def test_lab_lch_oklab_oklch_percent_scaling_and_alpha():
    assert UColor.css("lab(50 0 0)").to_lab() == pytest.approx((50, 0, 0), abs=1e-3)
    assert UColor.css("lch(50 20 180deg)").to_lch() == pytest.approx((50, 20, 180), abs=1e-3)
    assert UColor.css("oklab(50% 10% -10%)").to_oklab() == pytest.approx((0.5, 0.04, -0.04), abs=2e-6)
    assert UColor.css("oklch(70% 0.1 40 / 50%)").to_oklch() == pytest.approx((0.7, 0.1, 40), abs=3e-5)
    assert UColor.css("oklch(70% 25% 44.44444444444444grad)").to_oklch() == pytest.approx((0.7, 0.1, 40), abs=3e-5)
    assert UColor.css("lch(50 20 180 / 0.25)").alpha() == pytest.approx(0.25)


def test_color_function_profiles_all_match_java_api_coordinates():
    cases = [
        ("srgb", UColor.srgb, (0.2, 0.3, 0.4), "to_srgb"),
        ("srgb-linear", UColor.linear_srgb, (0.2, 0.3, 0.4), "to_linear_srgb"),
        ("display-p3", UColor.display_p3, (0.2, 0.3, 0.4), "to_display_p3"),
        ("a98-rgb", UColor.a98_rgb, (0.2, 0.3, 0.4), "to_a98_rgb"),
        ("rec2020", UColor.rec2020, (0.2, 0.3, 0.4), "to_rec2020"),
        ("prophoto-rgb", UColor.prophoto_rgb, (0.2, 0.3, 0.4), "to_prophoto_rgb"),
    ]
    for profile, factory, expected, getter in cases:
        color = UColor.css(f"color({profile} 0.2 0.3 0.4)")
        assert getattr(color, getter)() == pytest.approx(expected, abs=4e-5)
        assert factory(*expected).to_xyz_d65() == pytest.approx(color.to_xyz_d65(), abs=1e-8)
    assert UColor.css("color(xyz 0.25 0.5 0.75)").to_xyz_d65() == pytest.approx((0.25, 0.5, 0.75))
    assert UColor.css("color(xyz-d50 0.25 0.5 0.75)").to_xyz_d50() == pytest.approx((0.25, 0.5, 0.75), abs=2e-6)
    assert UColor.css("color(display-p3 1 0 0 / 25%)").alpha() == pytest.approx(0.25)


@pytest.mark.parametrize(
    "text",
    [
        "", "   ", "not-a-color", "currentColor", "#12", "#ggg", "#12345",
        "rgb(1 2)", "rgb(1 2 3 4 5)", "rgb(1 2 3 / 0.2 / 0.3)",
        "rgb(1 2 3 /)", "rgb(1 2 3 / 0.2 0.3)", "rgb(1 nope 3)",
        "rgb(1 NaN 3)", "rgb(1 Infinity 3)", "hsl(20% 50% 50%)",
        "hwb(1 2%)", "lab(50 0)", "lch(50 -1 20)", "oklch(0.5 -0.1 20)",
        "color(unmade-space 0 0 0)", "color(display-p3 0 0)", "unsupported(1 2 3)",
    ],
)
def test_invalid_and_unsupported_css_values_raise_value_error(text):
    with pytest.raises(ValueError):
        UColor.css(text)


def test_css_none_and_profile_catalog_contracts():
    with pytest.raises(TypeError):
        UColor.css(None)
    for left, right in (("aqua", "cyan"), ("fuchsia", "magenta"), ("gray", "grey")):
        assert UColor.css(left) == UColor.css(right)
    assert "transparent" not in names()
