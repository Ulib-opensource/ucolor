"""Double-precision color conversion primitives used by :mod:`ucolor`."""

from __future__ import annotations

import math
from collections.abc import Sequence


ANSI16_RGB: tuple[tuple[int, int, int], ...] = (
    (0, 0, 0),
    (205, 0, 0),
    (0, 205, 0),
    (205, 205, 0),
    (0, 0, 238),
    (205, 0, 205),
    (0, 205, 205),
    (229, 229, 229),
    (127, 127, 127),
    (255, 0, 0),
    (0, 255, 0),
    (255, 255, 0),
    (92, 92, 255),
    (255, 0, 255),
    (0, 255, 255),
    (255, 255, 255),
)


def require_finite(name: str, value: float) -> None:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def snap_unit(value: float) -> float:
    value = clamp(value, 0.0, 1.0)
    if value < 1e-7:
        return 0.0
    if value > 1.0 - 1e-7:
        return 1.0
    return value


def encoded_channel_to_byte(value: float) -> int:
    require_finite("RGB channel", value)
    return int(math.floor(clamp(value, 0.0, 1.0) * 255.0 + 0.5))


def encoded_rgb_to_bytes(rgb: Sequence[float]) -> tuple[int, int, int]:
    if len(rgb) != 3:
        raise ValueError("RGB must contain exactly three channels")
    return tuple(encoded_channel_to_byte(channel) for channel in rgb)  # type: ignore[return-value]


def gamma_encode(value: float) -> float:
    magnitude = abs(value)
    if magnitude <= 0.0031308:
        return 12.92 * value
    return math.copysign(1.055 * magnitude ** (1.0 / 2.4) - 0.055, value)


def gamma_decode(value: float) -> float:
    magnitude = abs(value)
    if magnitude <= 0.04045:
        return value / 12.92
    return math.copysign(((magnitude + 0.055) / 1.055) ** 2.4, value)


def hsl_to_srgb(hue: float, saturation: float, lightness: float) -> tuple[float, float, float]:
    require_finite("Hue", hue)
    require_finite("Saturation", saturation)
    require_finite("Lightness", lightness)
    saturation = clamp(saturation, 0.0, 100.0) / 100.0
    lightness = clamp(lightness, 0.0, 100.0) / 100.0
    hue = ((hue % 360.0) + 360.0) % 360.0
    chroma = (1.0 - abs(2.0 * lightness - 1.0)) * saturation
    second = chroma * (1.0 - abs((hue / 60.0) % 2.0 - 1.0))
    offset = lightness - chroma / 2.0
    if hue < 60.0:
        red, green, blue = chroma, second, 0.0
    elif hue < 120.0:
        red, green, blue = second, chroma, 0.0
    elif hue < 180.0:
        red, green, blue = 0.0, chroma, second
    elif hue < 240.0:
        red, green, blue = 0.0, second, chroma
    elif hue < 300.0:
        red, green, blue = second, 0.0, chroma
    else:
        red, green, blue = chroma, 0.0, second
    return red + offset, green + offset, blue + offset


def hsl_to_rgb(hue: float, saturation: float, lightness: float) -> tuple[int, int, int]:
    return encoded_rgb_to_bytes(hsl_to_srgb(hue, saturation, lightness))


def rgb_to_hsl_normalized(red: float, green: float, blue: float) -> tuple[float, float, float]:
    red, green, blue = snap_unit(red), snap_unit(green), snap_unit(blue)
    maximum = max(red, green, blue)
    minimum = min(red, green, blue)
    delta = maximum - minimum
    lightness = (maximum + minimum) / 2.0
    if delta == 0.0:
        return 0.0, 0.0, lightness * 100.0
    saturation = delta / (1.0 - abs(2.0 * lightness - 1.0))
    if maximum == red:
        hue = 60.0 * (((green - blue) / delta) % 6.0)
    elif maximum == green:
        hue = 60.0 * ((blue - red) / delta + 2.0)
    else:
        hue = 60.0 * ((red - green) / delta + 4.0)
    if hue < 0.0:
        hue += 360.0
    return hue, saturation * 100.0, lightness * 100.0


def rgb_to_hsl(red: int, green: int, blue: int) -> tuple[float, float, float]:
    return rgb_to_hsl_normalized(red / 255.0, green / 255.0, blue / 255.0)


def srgb_to_xyz(red: float, green: float, blue: float) -> tuple[float, float, float]:
    for name, value in (("sRGB red", red), ("sRGB green", green), ("sRGB blue", blue)):
        require_finite(name, value)
    return linear_srgb_to_xyz(gamma_decode(red), gamma_decode(green), gamma_decode(blue))


def linear_srgb_to_xyz(red: float, green: float, blue: float) -> tuple[float, float, float]:
    return (
        0.4123907993 * red + 0.3575843394 * green + 0.1804807884 * blue,
        0.2126390059 * red + 0.7151686788 * green + 0.0721923154 * blue,
        0.0193308187 * red + 0.1191947798 * green + 0.9505321522 * blue,
    )


def xyz_d65_to_linear_srgb(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (
        3.2409699419 * x - 1.5373831776 * y - 0.4986107603 * z,
        -0.9692436363 * x + 1.8759675015 * y + 0.0415550574 * z,
        0.0556300797 * x - 0.2039769589 * y + 1.0569715142 * z,
    )


def xyz_d65_to_srgb(x: float, y: float, z: float) -> tuple[float, float, float]:
    linear = xyz_d65_to_linear_srgb(x, y, z)
    return tuple(gamma_encode(channel) for channel in linear)  # type: ignore[return-value]


def xyz_d65_to_rgb(x: float, y: float, z: float) -> tuple[int, int, int]:
    return encoded_rgb_to_bytes(xyz_d65_to_srgb(x, y, z))


def display_p3_to_xyz(red: float, green: float, blue: float) -> tuple[float, float, float]:
    for name, value in (("Display-P3 red", red), ("Display-P3 green", green), ("Display-P3 blue", blue)):
        require_finite(name, value)
    red, green, blue = gamma_decode(red), gamma_decode(green), gamma_decode(blue)
    return (
        0.4865709486 * red + 0.2656676932 * green + 0.1982172852 * blue,
        0.2289745641 * red + 0.6917385218 * green + 0.0792869141 * blue,
        0.0451133819 * green + 1.0439443689 * blue,
    )


def xyz_d65_to_display_p3(x: float, y: float, z: float) -> tuple[float, float, float]:
    red = 2.4934969119 * x - 0.9313836179 * y - 0.4027107845 * z
    green = -0.8294889696 * x + 1.7626640603 * y + 0.0236246858 * z
    blue = 0.0358458302 * x - 0.0761723893 * y + 0.9568845240 * z
    return gamma_encode(red), gamma_encode(green), gamma_encode(blue)


def linear_display_p3_to_xyz(red: float, green: float, blue: float) -> tuple[float, float, float]:
    for name, value in (("Linear Display-P3 red", red), ("Linear Display-P3 green", green), ("Linear Display-P3 blue", blue)):
        require_finite(name, value)
    return (
        0.4865709486 * red + 0.2656676932 * green + 0.1982172852 * blue,
        0.2289745641 * red + 0.6917385218 * green + 0.0792869141 * blue,
        0.0451133819 * green + 1.0439443689 * blue,
    )


def xyz_d65_to_linear_display_p3(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (
        2.4934969119 * x - 0.9313836179 * y - 0.4027107845 * z,
        -0.8294889696 * x + 1.7626640603 * y + 0.0236246858 * z,
        0.0358458302 * x - 0.0761723893 * y + 0.9568845240 * z,
    )


def xyz_d50_to_d65(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (
        0.9555766 * x - 0.0230393 * y + 0.0631636 * z,
        -0.0282895 * x + 1.0099416 * y + 0.0210077 * z,
        0.0122982 * x - 0.0204830 * y + 1.3299098 * z,
    )


def xyz_d65_to_d50(x: float, y: float, z: float) -> tuple[float, float, float]:
    return (
        1.0478112 * x + 0.0228866 * y - 0.0501270 * z,
        0.0295424 * x + 0.9904844 * y - 0.0170491 * z,
        -0.0092345 * x + 0.0150436 * y + 0.7521316 * z,
    )


def _signed_power(value: float, exponent: float) -> float:
    return math.copysign(abs(value) ** exponent, value)


def prophoto_rgb_to_xyz_d65(red: float, green: float, blue: float) -> tuple[float, float, float]:
    _require_rgb_finite("ProPhoto RGB", red, green, blue)
    def decode(value: float) -> float:
        magnitude = abs(value)
        return math.copysign(magnitude / 16.0 if magnitude < 16.0 / 512.0 else magnitude ** 1.8, value)
    red, green, blue = decode(red), decode(green), decode(blue)
    x50 = 0.7976749 * red + 0.1351917 * green + 0.0313534 * blue
    y50 = 0.2880402 * red + 0.7118741 * green + 0.0000857 * blue
    z50 = 0.8252100 * blue
    return xyz_d50_to_d65(x50, y50, z50)


def xyz_d65_to_prophoto_rgb(x: float, y: float, z: float) -> tuple[float, float, float]:
    d50 = xyz_d65_to_d50(x, y, z)
    red = 1.3459433 * d50[0] - 0.2556075 * d50[1] - 0.0511118 * d50[2]
    green = -0.5445989 * d50[0] + 1.5081673 * d50[1] + 0.0205351 * d50[2]
    blue = 1.2118128 * d50[2]
    def encode(value: float) -> float:
        magnitude = abs(value)
        return math.copysign(magnitude * 16.0 if magnitude < 1.0 / 512.0 else magnitude ** (1.0 / 1.8), value)
    return encode(red), encode(green), encode(blue)


def a98_rgb_to_xyz_d65(red: float, green: float, blue: float) -> tuple[float, float, float]:
    _require_rgb_finite("A98-RGB", red, green, blue)
    red, green, blue = (_signed_power(value, 563.0 / 256.0) for value in (red, green, blue))
    return (
        0.5767309 * red + 0.1855540 * green + 0.1881852 * blue,
        0.2973769 * red + 0.6273491 * green + 0.0752741 * blue,
        0.0270343 * red + 0.0706872 * green + 0.9911085 * blue,
    )


def xyz_d65_to_a98_rgb(x: float, y: float, z: float) -> tuple[float, float, float]:
    red = 2.0413690 * x - 0.5649464 * y - 0.3446944 * z
    green = -0.9692660 * x + 1.8760108 * y + 0.0415560 * z
    blue = 0.0134474 * x - 0.1183897 * y + 1.0154096 * z
    return tuple(_signed_power(value, 256.0 / 563.0) for value in (red, green, blue))  # type: ignore[return-value]


def rec2020_rgb_to_xyz_d65(red: float, green: float, blue: float) -> tuple[float, float, float]:
    _require_rgb_finite("Rec. 2020", red, green, blue)
    red, green, blue = (_rec2020_decode(value) for value in (red, green, blue))
    return (
        0.6369580483 * red + 0.1446169036 * green + 0.1688809752 * blue,
        0.2627002120 * red + 0.6779980715 * green + 0.0593017165 * blue,
        0.0280726930 * green + 1.0609850577 * blue,
    )


def xyz_d65_to_rec2020(x: float, y: float, z: float) -> tuple[float, float, float]:
    red = 1.7166511880 * x - 0.3556707838 * y - 0.2533662814 * z
    green = -0.6666843518 * x + 1.6164812366 * y + 0.0157685458 * z
    blue = 0.0176398574 * x - 0.0427706133 * y + 0.9421031212 * z
    return tuple(_rec2020_encode(value) for value in (red, green, blue))  # type: ignore[return-value]


def _rec2020_decode(value: float) -> float:
    magnitude = abs(value)
    beta = 0.018053968510807
    alpha = 1.09929682680944
    if magnitude < 4.5 * beta:
        return value / 4.5
    return math.copysign(((magnitude + alpha - 1.0) / alpha) ** (1.0 / 0.45), value)


def _rec2020_encode(value: float) -> float:
    magnitude = abs(value)
    beta = 0.018053968510807
    alpha = 1.09929682680944
    if magnitude < beta:
        return 4.5 * value
    return math.copysign(alpha * magnitude ** 0.45 - (alpha - 1.0), value)


def lab_to_xyz_d65(lightness: float, a: float, b: float) -> tuple[float, float, float]:
    for name, value in (("Lab lightness", lightness), ("Lab a", a), ("Lab b", b)):
        require_finite(name, value)
    fy = (lightness + 16.0) / 116.0
    fx, fz = fy + a / 500.0, fy - b / 200.0
    delta = 6.0 / 29.0
    x50 = 0.96422 * _lab_inverse(fx, delta)
    y50 = _lab_inverse(fy, delta)
    z50 = 0.82521 * _lab_inverse(fz, delta)
    return xyz_d50_to_d65(x50, y50, z50)


def xyz_d65_to_lab(x: float, y: float, z: float) -> tuple[float, float, float]:
    d50 = xyz_d65_to_d50(x, y, z)
    delta = 6.0 / 29.0
    fx = _lab_forward(d50[0] / 0.96422, delta)
    fy = _lab_forward(d50[1], delta)
    fz = _lab_forward(d50[2] / 0.82521, delta)
    return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)


def lch_to_xyz_d65(lightness: float, chroma: float, hue: float) -> tuple[float, float, float]:
    require_finite("LCH chroma", chroma)
    require_finite("LCH hue", hue)
    if chroma < 0.0:
        raise ValueError("LCH chroma cannot be negative")
    radians = math.radians(((hue % 360.0) + 360.0) % 360.0)
    return lab_to_xyz_d65(lightness, chroma * math.cos(radians), chroma * math.sin(radians))


def _lab_inverse(value: float, delta: float) -> float:
    return value ** 3 if value > delta else 3.0 * delta * delta * (value - 4.0 / 29.0)


def _lab_forward(value: float, delta: float) -> float:
    delta3 = delta ** 3
    return math.copysign(abs(value) ** (1.0 / 3.0), value) if value > delta3 else value / (3.0 * delta * delta) + 4.0 / 29.0


def oklab_to_linear_srgb(lightness: float, a: float, b: float) -> tuple[float, float, float]:
    for name, value in (("OKLab lightness", lightness), ("OKLab a", a), ("OKLab b", b)):
        require_finite(name, value)
    lp = lightness + 0.3963377774 * a + 0.2158037573 * b
    mp = lightness - 0.1055613458 * a - 0.0638541728 * b
    sp = lightness - 0.0894841775 * a - 1.2914855480 * b
    ll, mm, ss = lp ** 3, mp ** 3, sp ** 3
    return (
        4.0767416621 * ll - 3.3077115913 * mm + 0.2309699292 * ss,
        -1.2684380046 * ll + 2.6097574011 * mm - 0.3413193965 * ss,
        -0.0041960863 * ll - 0.7034186147 * mm + 1.7076147010 * ss,
    )


def oklab_to_xyz_d65(lightness: float, a: float, b: float) -> tuple[float, float, float]:
    return linear_srgb_to_xyz(*oklab_to_linear_srgb(lightness, a, b))


def oklch_to_xyz_d65(lightness: float, chroma: float, hue: float) -> tuple[float, float, float]:
    require_finite("OKLCH chroma", chroma)
    require_finite("OKLCH hue", hue)
    if chroma < 0.0:
        raise ValueError("OKLCH chroma cannot be negative")
    radians = math.radians(((hue % 360.0) + 360.0) % 360.0)
    return oklab_to_xyz_d65(lightness, chroma * math.cos(radians), chroma * math.sin(radians))


def linear_srgb_to_oklab(red: float, green: float, blue: float) -> tuple[float, float, float]:
    ll = 0.4122214708 * red + 0.5363325363 * green + 0.0514459929 * blue
    mm = 0.2119034982 * red + 0.6806995451 * green + 0.1073969566 * blue
    ss = 0.0883024619 * red + 0.2817188376 * green + 0.6299787005 * blue
    lp, mp, sp = math.copysign(abs(ll) ** (1.0 / 3.0), ll), math.copysign(abs(mm) ** (1.0 / 3.0), mm), math.copysign(abs(ss) ** (1.0 / 3.0), ss)
    return (
        0.2104542553 * lp + 0.7936177850 * mp - 0.0040720468 * sp,
        1.9779984951 * lp - 2.4285922050 * mp + 0.4505937099 * sp,
        0.0259040371 * lp + 0.7827717662 * mp - 0.8086757660 * sp,
    )


def xyz_d65_to_oklab(x: float, y: float, z: float) -> tuple[float, float, float]:
    return linear_srgb_to_oklab(*xyz_d65_to_linear_srgb(x, y, z))


def xyz_d65_to_oklch(x: float, y: float, z: float) -> tuple[float, float, float]:
    lightness, a, b = xyz_d65_to_oklab(x, y, z)
    chroma = math.hypot(a, b)
    hue = 0.0 if chroma < 1e-12 else math.degrees(math.atan2(b, a)) % 360.0
    return lightness, chroma, hue


def oklch_to_rgb(lightness: float, chroma: float, hue: float) -> tuple[int, int, int]:
    return xyz_d65_to_rgb(*oklch_to_xyz_d65(lightness, chroma, hue))


def rgb_to_oklab(red: int, green: int, blue: int) -> tuple[float, float, float]:
    return linear_srgb_to_oklab(*(
        gamma_decode(channel / 255.0) for channel in (red, green, blue)
    ))


def rgb_to_oklch(red: int, green: int, blue: int) -> tuple[float, float, float]:
    x, y, z = srgb_to_xyz(red / 255.0, green / 255.0, blue / 255.0)
    return xyz_d65_to_oklch(x, y, z)


def cmyk_to_srgb(cyan: float, magenta: float, yellow: float, key: float) -> tuple[float, float, float]:
    for name, value in (("Cyan", cyan), ("Magenta", magenta), ("Yellow", yellow), ("Key", key)):
        require_finite(name, value)
    c, m, y, k = (clamp(value, 0.0, 100.0) / 100.0 for value in (cyan, magenta, yellow, key))
    return (1.0 - c) * (1.0 - k), (1.0 - m) * (1.0 - k), (1.0 - y) * (1.0 - k)


def rgb_to_cmyk(red: float, green: float, blue: float) -> tuple[float, float, float, float]:
    red, green, blue = snap_unit(red), snap_unit(green), snap_unit(blue)
    key = 1.0 - max(red, green, blue)
    if key >= 1.0:
        return 0.0, 0.0, 0.0, 100.0
    divisor = 1.0 - key
    return (
        (1.0 - red - key) / divisor * 100.0,
        (1.0 - green - key) / divisor * 100.0,
        (1.0 - blue - key) / divisor * 100.0,
        key * 100.0,
    )


def _require_rgb_finite(space: str, red: float, green: float, blue: float) -> None:
    require_finite(f"{space} red", red)
    require_finite(f"{space} green", green)
    require_finite(f"{space} blue", blue)


def standard_xterm256_palette() -> tuple[tuple[int, int, int], ...]:
    palette = list(ANSI16_RGB)
    levels = (0, 95, 135, 175, 215, 255)
    for red in levels:
        for green in levels:
            for blue in levels:
                palette.append((red, green, blue))
    for index in range(24):
        gray = 8 + 10 * index
        palette.append((gray, gray, gray))
    return tuple(palette)


def _palette_to_oklab(palette: Sequence[Sequence[int]]) -> tuple[tuple[float, float, float], ...]:
    return tuple(rgb_to_oklab(*rgb) for rgb in palette)


_ANSI16_OKLAB = _palette_to_oklab(ANSI16_RGB)
_XTERM256_RGB = standard_xterm256_palette()
_XTERM256_OKLAB = _palette_to_oklab(_XTERM256_RGB)


def nearest_palette_index(red: int, green: int, blue: int, palette_oklab: Sequence[Sequence[float]]) -> int:
    color = rgb_to_oklab(red, green, blue)
    best_index = 0
    best_distance = math.inf
    for index, candidate in enumerate(palette_oklab):
        distance = sum((color[channel] - candidate[channel]) ** 2 for channel in range(3))
        if distance < best_distance:
            best_distance, best_index = distance, index
    return best_index


def rgb_to_16(red: int, green: int, blue: int) -> int:
    return nearest_palette_index(red, green, blue, _ANSI16_OKLAB)


def rgb_to_256(red: int, green: int, blue: int) -> int:
    return nearest_palette_index(red, green, blue, _XTERM256_OKLAB)


def palette_to_oklab(palette: Sequence[Sequence[int]]) -> tuple[tuple[float, float, float], ...]:
    return _palette_to_oklab(palette)


def standard_ansi16_palette() -> tuple[tuple[int, int, int], ...]:
    return tuple((color[0], color[1], color[2]) for color in ANSI16_RGB)


def standard_xterm256_palette_copy() -> tuple[tuple[int, int, int], ...]:
    return tuple((color[0], color[1], color[2]) for color in _XTERM256_RGB)
