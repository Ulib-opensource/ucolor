<?php

declare(strict_types=1);

namespace UColor;

/** Double-precision color conversion primitives shared by UColor and palette matching. */
final class ColorConvert
{
    /** @var list<array{0: int, 1: int, 2: int}> */
    private const ANSI16_RGB = [
        [0, 0, 0], [205, 0, 0], [0, 205, 0], [205, 205, 0],
        [0, 0, 238], [205, 0, 205], [0, 205, 205], [229, 229, 229],
        [127, 127, 127], [255, 0, 0], [0, 255, 0], [255, 255, 0],
        [92, 92, 255], [255, 0, 255], [0, 255, 255], [255, 255, 255],
    ];

    /** @var ?list<array{0: int, 1: int, 2: int}> */
    private static ?array $xterm256Rgb = null;
    /** @var ?list<array{0: float, 1: float, 2: float}> */
    private static ?array $ansi16Oklab = null;
    /** @var ?list<array{0: float, 1: float, 2: float}> */
    private static ?array $xterm256Oklab = null;

    private function __construct()
    {
    }

    public static function clamp(float $value, float $minimum, float $maximum): float
    {
        return max($minimum, min($maximum, $value));
    }

    /** Remove tiny matrix-rounding errors at the ends of the unit interval. */
    public static function snapUnit(float $value): float
    {
        $value = self::clamp($value, 0.0, 1.0);
        if ($value < 1.0e-7) {
            return 0.0;
        }
        if ($value > 1.0 - 1.0e-7) {
            return 1.0;
        }
        return $value;
    }

    public static function requireFinite(string $name, float $value): void
    {
        if (!is_finite($value)) {
            throw new \InvalidArgumentException($name . ' must be finite');
        }
    }

    public static function wrapDegrees(float $degrees): float
    {
        $wrapped = fmod($degrees, 360.0);
        return $wrapped < 0.0 ? $wrapped + 360.0 : $wrapped;
    }

    public static function encodedChannelToByte(float $value): int
    {
        self::requireFinite('RGB channel', $value);
        return (int) round(self::clamp($value, 0.0, 1.0) * 255.0, 0, PHP_ROUND_HALF_UP);
    }

    /** @param array<int, int|float> $rgb @return array{0: int, 1: int, 2: int} */
    public static function encodedRgbToBytes(array $rgb): array
    {
        if (count($rgb) !== 3) {
            throw new \InvalidArgumentException('RGB must contain exactly three channels');
        }
        return [
            self::encodedChannelToByte((float) $rgb[0]),
            self::encodedChannelToByte((float) $rgb[1]),
            self::encodedChannelToByte((float) $rgb[2]),
        ];
    }

    /** HSL degrees and percentages to encoded sRGB channels. */
    public static function hslToSrgb(float $hue, float $saturation, float $lightness): array
    {
        self::requireFinite('Hue', $hue);
        self::requireFinite('Saturation', $saturation);
        self::requireFinite('Lightness', $lightness);
        $s = self::clamp($saturation, 0.0, 100.0) / 100.0;
        $l = self::clamp($lightness, 0.0, 100.0) / 100.0;
        $h = self::wrapDegrees($hue);

        $chroma = (1.0 - abs(2.0 * $l - 1.0)) * $s;
        $x = $chroma * (1.0 - abs(fmod($h / 60.0, 2.0) - 1.0));
        $m = $l - $chroma / 2.0;
        if ($h < 60.0) {
            [$red, $green, $blue] = [$chroma, $x, 0.0];
        } elseif ($h < 120.0) {
            [$red, $green, $blue] = [$x, $chroma, 0.0];
        } elseif ($h < 180.0) {
            [$red, $green, $blue] = [0.0, $chroma, $x];
        } elseif ($h < 240.0) {
            [$red, $green, $blue] = [0.0, $x, $chroma];
        } elseif ($h < 300.0) {
            [$red, $green, $blue] = [$x, 0.0, $chroma];
        } else {
            [$red, $green, $blue] = [$chroma, 0.0, $x];
        }
        return [$red + $m, $green + $m, $blue + $m];
    }

    public static function rgbToHsl(float $red, float $green, float $blue): array
    {
        $red = self::snapUnit($red);
        $green = self::snapUnit($green);
        $blue = self::snapUnit($blue);
        $maximum = max($red, $green, $blue);
        $minimum = min($red, $green, $blue);
        $delta = $maximum - $minimum;
        $lightness = ($maximum + $minimum) / 2.0;
        if ($delta === 0.0) {
            return [0.0, 0.0, $lightness * 100.0];
        }
        $saturation = $delta / (1.0 - abs(2.0 * $lightness - 1.0));
        if ($maximum === $red) {
            $hue = 60.0 * fmod(($green - $blue) / $delta, 6.0);
        } elseif ($maximum === $green) {
            $hue = 60.0 * (($blue - $red) / $delta + 2.0);
        } else {
            $hue = 60.0 * (($red - $green) / $delta + 4.0);
        }
        if ($hue < 0.0) {
            $hue += 360.0;
        }
        return [$hue, $saturation * 100.0, $lightness * 100.0];
    }

    public static function gammaEncode(float $value): float
    {
        $magnitude = abs($value);
        if ($magnitude <= 0.0031308) {
            return 12.92 * $value;
        }
        $encoded = 1.055 * pow($magnitude, 1.0 / 2.4) - 0.055;
        return $value < 0.0 ? -$encoded : $encoded;
    }

    public static function gammaDecode(float $value): float
    {
        $magnitude = abs($value);
        if ($magnitude <= 0.04045) {
            return $value / 12.92;
        }
        $decoded = pow(($magnitude + 0.055) / 1.055, 2.4);
        return $value < 0.0 ? -$decoded : $decoded;
    }

    public static function srgbToXyz(float $red, float $green, float $blue): array
    {
        self::requireFinite('sRGB red', $red);
        self::requireFinite('sRGB green', $green);
        self::requireFinite('sRGB blue', $blue);
        return self::linearSrgbToXyz(
            self::gammaDecode($red),
            self::gammaDecode($green),
            self::gammaDecode($blue),
        );
    }

    public static function linearSrgbToXyz(float $red, float $green, float $blue): array
    {
        return [
            0.4123907993 * $red + 0.3575843394 * $green + 0.1804807884 * $blue,
            0.2126390059 * $red + 0.7151686788 * $green + 0.0721923154 * $blue,
            0.0193308187 * $red + 0.1191947798 * $green + 0.9505321522 * $blue,
        ];
    }

    public static function xyzD65ToLinearSrgb(float $x, float $y, float $z): array
    {
        return [
            3.2409699419 * $x - 1.5373831776 * $y - 0.4986107603 * $z,
            -0.9692436363 * $x + 1.8759675015 * $y + 0.0415550574 * $z,
            0.0556300797 * $x - 0.2039769589 * $y + 1.0569715142 * $z,
        ];
    }

    public static function xyzD65ToSrgbEncoded(float $x, float $y, float $z): array
    {
        return array_map(self::gammaEncode(...), self::xyzD65ToLinearSrgb($x, $y, $z));
    }

    public static function xyzD65ToSrgb(float $x, float $y, float $z): array
    {
        return self::encodedRgbToBytes(self::xyzD65ToSrgbEncoded($x, $y, $z));
    }

    public static function displayP3ToXyz(float $red, float $green, float $blue): array
    {
        self::requireRgbFinite('Display-P3', $red, $green, $blue);
        $red = self::gammaDecode($red);
        $green = self::gammaDecode($green);
        $blue = self::gammaDecode($blue);
        return [
            0.4865709486 * $red + 0.2656676932 * $green + 0.1982172852 * $blue,
            0.2289745641 * $red + 0.6917385218 * $green + 0.0792869141 * $blue,
            0.0451133819 * $green + 1.0439443689 * $blue,
        ];
    }

    public static function xyzD65ToDisplayP3(float $x, float $y, float $z): array
    {
        $red = 2.4934969119 * $x - 0.9313836179 * $y - 0.4027107845 * $z;
        $green = -0.8294889696 * $x + 1.7626640603 * $y + 0.0236246858 * $z;
        $blue = 0.0358458302 * $x - 0.0761723893 * $y + 0.9568845240 * $z;
        return [self::gammaEncode($red), self::gammaEncode($green), self::gammaEncode($blue)];
    }

    public static function linearDisplayP3ToXyz(float $red, float $green, float $blue): array
    {
        self::requireRgbFinite('Linear Display-P3', $red, $green, $blue);
        return [
            0.4865709486 * $red + 0.2656676932 * $green + 0.1982172852 * $blue,
            0.2289745641 * $red + 0.6917385218 * $green + 0.0792869141 * $blue,
            0.0451133819 * $green + 1.0439443689 * $blue,
        ];
    }

    public static function xyzD65ToLinearDisplayP3(float $x, float $y, float $z): array
    {
        return [
            2.4934969119 * $x - 0.9313836179 * $y - 0.4027107845 * $z,
            -0.8294889696 * $x + 1.7626640603 * $y + 0.0236246858 * $z,
            0.0358458302 * $x - 0.0761723893 * $y + 0.9568845240 * $z,
        ];
    }

    public static function xyzD50ToD65(float $x, float $y, float $z): array
    {
        return [
            0.9555766 * $x - 0.0230393 * $y + 0.0631636 * $z,
            -0.0282895 * $x + 1.0099416 * $y + 0.0210077 * $z,
            0.0122982 * $x - 0.0204830 * $y + 1.3299098 * $z,
        ];
    }

    public static function xyzD65ToD50(float $x, float $y, float $z): array
    {
        return [
            1.0478112 * $x + 0.0228866 * $y - 0.0501270 * $z,
            0.0295424 * $x + 0.9904844 * $y - 0.0170491 * $z,
            -0.0092345 * $x + 0.0150436 * $y + 0.7521316 * $z,
        ];
    }

    private static function signedPow(float $value, float $exponent): float
    {
        $magnitude = pow(abs($value), $exponent);
        return $value < 0.0 ? -$magnitude : $magnitude;
    }

    private static function proPhotoDecode(float $value): float
    {
        $magnitude = abs($value);
        $linear = $magnitude < (16.0 / 512.0) ? $magnitude / 16.0 : pow($magnitude, 1.8);
        return $value < 0.0 ? -$linear : $linear;
    }

    private static function proPhotoEncode(float $value): float
    {
        $magnitude = abs($value);
        $encoded = $magnitude < (1.0 / 512.0) ? $magnitude * 16.0 : pow($magnitude, 1.0 / 1.8);
        return $value < 0.0 ? -$encoded : $encoded;
    }

    public static function proPhotoRgbToXyzD65(float $red, float $green, float $blue): array
    {
        self::requireRgbFinite('ProPhoto RGB', $red, $green, $blue);
        $red = self::proPhotoDecode($red);
        $green = self::proPhotoDecode($green);
        $blue = self::proPhotoDecode($blue);
        $x50 = 0.7976749 * $red + 0.1351917 * $green + 0.0313534 * $blue;
        $y50 = 0.2880402 * $red + 0.7118741 * $green + 0.0000857 * $blue;
        $z50 = 0.8252100 * $blue;
        return self::xyzD50ToD65($x50, $y50, $z50);
    }

    public static function xyzD65ToProPhotoRgb(float $x, float $y, float $z): array
    {
        [$x50, $y50, $z50] = self::xyzD65ToD50($x, $y, $z);
        $red = 1.3459433 * $x50 - 0.2556075 * $y50 - 0.0511118 * $z50;
        $green = -0.5445989 * $x50 + 1.5081673 * $y50 + 0.0205351 * $z50;
        $blue = 1.2118128 * $z50;
        return [self::proPhotoEncode($red), self::proPhotoEncode($green), self::proPhotoEncode($blue)];
    }

    public static function a98RgbToXyzD65(float $red, float $green, float $blue): array
    {
        self::requireRgbFinite('A98-RGB', $red, $green, $blue);
        $red = self::signedPow($red, 563.0 / 256.0);
        $green = self::signedPow($green, 563.0 / 256.0);
        $blue = self::signedPow($blue, 563.0 / 256.0);
        return [
            0.5767309 * $red + 0.1855540 * $green + 0.1881852 * $blue,
            0.2973769 * $red + 0.6273491 * $green + 0.0752741 * $blue,
            0.0270343 * $red + 0.0706872 * $green + 0.9911085 * $blue,
        ];
    }

    public static function xyzD65ToA98Rgb(float $x, float $y, float $z): array
    {
        $red = 2.0413690 * $x - 0.5649464 * $y - 0.3446944 * $z;
        $green = -0.9692660 * $x + 1.8760108 * $y + 0.0415560 * $z;
        $blue = 0.0134474 * $x - 0.1183897 * $y + 1.0154096 * $z;
        return [
            self::signedPow($red, 256.0 / 563.0),
            self::signedPow($green, 256.0 / 563.0),
            self::signedPow($blue, 256.0 / 563.0),
        ];
    }

    private static function rec2020Decode(float $value): float
    {
        $magnitude = abs($value);
        $beta = 0.018053968510807;
        $alpha = 1.09929682680944;
        if ($magnitude < 4.5 * $beta) {
            return $value / 4.5;
        }
        $decoded = pow(($magnitude + $alpha - 1.0) / $alpha, 1.0 / 0.45);
        return $value < 0.0 ? -$decoded : $decoded;
    }

    private static function rec2020Encode(float $value): float
    {
        $magnitude = abs($value);
        $beta = 0.018053968510807;
        $alpha = 1.09929682680944;
        if ($magnitude < $beta) {
            return 4.5 * $value;
        }
        $encoded = $alpha * pow($magnitude, 0.45) - ($alpha - 1.0);
        return $value < 0.0 ? -$encoded : $encoded;
    }

    public static function rec2020RgbToXyzD65(float $red, float $green, float $blue): array
    {
        self::requireRgbFinite('Rec. 2020', $red, $green, $blue);
        $red = self::rec2020Decode($red);
        $green = self::rec2020Decode($green);
        $blue = self::rec2020Decode($blue);
        return [
            0.6369580483 * $red + 0.1446169036 * $green + 0.1688809752 * $blue,
            0.2627002120 * $red + 0.6779980715 * $green + 0.0593017165 * $blue,
            0.0280726930 * $green + 1.0609850577 * $blue,
        ];
    }

    public static function xyzD65ToRec2020(float $x, float $y, float $z): array
    {
        $red = 1.7166511880 * $x - 0.3556707838 * $y - 0.2533662814 * $z;
        $green = -0.6666843518 * $x + 1.6164812366 * $y + 0.0157685458 * $z;
        $blue = 0.0176398574 * $x - 0.0427706133 * $y + 0.9421031212 * $z;
        return [self::rec2020Encode($red), self::rec2020Encode($green), self::rec2020Encode($blue)];
    }

    private static function labInverse(float $value, float $delta): float
    {
        return $value > $delta
            ? $value * $value * $value
            : 3.0 * $delta * $delta * ($value - 4.0 / 29.0);
    }

    private static function labForward(float $value, float $delta): float
    {
        $delta3 = $delta * $delta * $delta;
        return $value > $delta3
            ? self::signedPow($value, 1.0 / 3.0)
            : $value / (3.0 * $delta * $delta) + 4.0 / 29.0;
    }

    public static function labToXyzD65(float $lightness, float $a, float $b): array
    {
        self::requireFinite('Lab lightness', $lightness);
        self::requireFinite('Lab a', $a);
        self::requireFinite('Lab b', $b);
        $fy = ($lightness + 16.0) / 116.0;
        $fx = $fy + $a / 500.0;
        $fz = $fy - $b / 200.0;
        $delta = 6.0 / 29.0;
        $x50 = 0.96422 * self::labInverse($fx, $delta);
        $y50 = self::labInverse($fy, $delta);
        $z50 = 0.82521 * self::labInverse($fz, $delta);
        return self::xyzD50ToD65($x50, $y50, $z50);
    }

    public static function xyzD65ToLab(float $x, float $y, float $z): array
    {
        [$x50, $y50, $z50] = self::xyzD65ToD50($x, $y, $z);
        $delta = 6.0 / 29.0;
        $fx = self::labForward($x50 / 0.96422, $delta);
        $fy = self::labForward($y50, $delta);
        $fz = self::labForward($z50 / 0.82521, $delta);
        return [116.0 * $fy - 16.0, 500.0 * ($fx - $fy), 200.0 * ($fy - $fz)];
    }

    public static function lchToXyzD65(float $lightness, float $chroma, float $hue): array
    {
        self::requireFinite('LCH chroma', $chroma);
        self::requireFinite('LCH hue', $hue);
        if ($chroma < 0.0) {
            throw new \InvalidArgumentException('LCH chroma cannot be negative');
        }
        $radians = deg2rad(self::wrapDegrees($hue));
        return self::labToXyzD65($lightness, $chroma * cos($radians), $chroma * sin($radians));
    }

    public static function oklabToLinearSrgb(float $lightness, float $a, float $b): array
    {
        self::requireFinite('OKLab lightness', $lightness);
        self::requireFinite('OKLab a', $a);
        self::requireFinite('OKLab b', $b);
        $lp = $lightness + 0.3963377774 * $a + 0.2158037573 * $b;
        $mp = $lightness - 0.1055613458 * $a - 0.0638541728 * $b;
        $sp = $lightness - 0.0894841775 * $a - 1.2914855480 * $b;
        $ll = $lp * $lp * $lp;
        $mm = $mp * $mp * $mp;
        $ss = $sp * $sp * $sp;
        return [
            4.0767416621 * $ll - 3.3077115913 * $mm + 0.2309699292 * $ss,
            -1.2684380046 * $ll + 2.6097574011 * $mm - 0.3413193965 * $ss,
            -0.0041960863 * $ll - 0.7034186147 * $mm + 1.7076147010 * $ss,
        ];
    }

    public static function oklabToXyzD65(float $lightness, float $a, float $b): array
    {
        return self::linearSrgbToXyz(...self::oklabToLinearSrgb($lightness, $a, $b));
    }

    public static function oklchToXyzD65(float $lightness, float $chroma, float $hue): array
    {
        self::requireFinite('OKLCH chroma', $chroma);
        self::requireFinite('OKLCH hue', $hue);
        if ($chroma < 0.0) {
            throw new \InvalidArgumentException('OKLCH chroma cannot be negative');
        }
        $radians = deg2rad(self::wrapDegrees($hue));
        return self::oklabToXyzD65($lightness, $chroma * cos($radians), $chroma * sin($radians));
    }

    public static function linearSrgbToOklab(float $red, float $green, float $blue): array
    {
        $ll = 0.4122214708 * $red + 0.5363325363 * $green + 0.0514459929 * $blue;
        $mm = 0.2119034982 * $red + 0.6806995451 * $green + 0.1073969566 * $blue;
        $ss = 0.0883024619 * $red + 0.2817188376 * $green + 0.6299787005 * $blue;
        $lp = self::signedPow($ll, 1.0 / 3.0);
        $mp = self::signedPow($mm, 1.0 / 3.0);
        $sp = self::signedPow($ss, 1.0 / 3.0);
        return [
            0.2104542553 * $lp + 0.7936177850 * $mp - 0.0040720468 * $sp,
            1.9779984951 * $lp - 2.4285922050 * $mp + 0.4505937099 * $sp,
            0.0259040371 * $lp + 0.7827717662 * $mp - 0.8086757660 * $sp,
        ];
    }

    public static function xyzD65ToOklab(float $x, float $y, float $z): array
    {
        return self::linearSrgbToOklab(...self::xyzD65ToLinearSrgb($x, $y, $z));
    }

    public static function xyzD65ToOklch(float $x, float $y, float $z): array
    {
        [$lightness, $a, $b] = self::xyzD65ToOklab($x, $y, $z);
        $chroma = hypot($a, $b);
        $hue = $chroma < 1.0e-12 ? 0.0 : rad2deg(atan2($b, $a));
        if ($hue < 0.0) {
            $hue += 360.0;
        }
        return [$lightness, $chroma, $hue];
    }

    public static function cmykToSrgb(float $cyan, float $magenta, float $yellow, float $key): array
    {
        foreach ([['Cyan', $cyan], ['Magenta', $magenta], ['Yellow', $yellow], ['Key', $key]] as [$name, $value]) {
            self::requireFinite($name, $value);
        }
        $c = self::clamp($cyan, 0.0, 100.0) / 100.0;
        $m = self::clamp($magenta, 0.0, 100.0) / 100.0;
        $y = self::clamp($yellow, 0.0, 100.0) / 100.0;
        $k = self::clamp($key, 0.0, 100.0) / 100.0;
        return [(1.0 - $c) * (1.0 - $k), (1.0 - $m) * (1.0 - $k), (1.0 - $y) * (1.0 - $k)];
    }

    public static function rgbToCmyk(float $red, float $green, float $blue): array
    {
        $red = self::snapUnit($red);
        $green = self::snapUnit($green);
        $blue = self::snapUnit($blue);
        $key = 1.0 - max($red, $green, $blue);
        if ($key >= 1.0) {
            return [0.0, 0.0, 0.0, 100.0];
        }
        $divisor = 1.0 - $key;
        return [
            (1.0 - $red - $key) / $divisor * 100.0,
            (1.0 - $green - $key) / $divisor * 100.0,
            (1.0 - $blue - $key) / $divisor * 100.0,
            $key * 100.0,
        ];
    }

    /** @param array<int, mixed> $palette @return list<array{0: int, 1: int, 2: int}> */
    public static function paletteToOklab(array $palette): array
    {
        $table = [];
        foreach ($palette as $rgb) {
            if (!is_array($rgb) || count($rgb) !== 3) {
                throw new \InvalidArgumentException('Each palette color must contain three RGB channels');
            }
            $table[] = self::rgbToOklab((int) $rgb[0], (int) $rgb[1], (int) $rgb[2]);
        }
        return $table;
    }

    public static function rgbToOklab(int $red, int $green, int $blue): array
    {
        return self::linearSrgbToOklab(
            self::gammaDecode($red / 255.0),
            self::gammaDecode($green / 255.0),
            self::gammaDecode($blue / 255.0),
        );
    }

    public static function nearestPaletteIndex(int $red, int $green, int $blue, array $paletteOklab): int
    {
        $color = self::rgbToOklab($red, $green, $blue);
        $nearest = 0;
        $bestDistance = INF;
        foreach ($paletteOklab as $index => $candidate) {
            $dL = $color[0] - $candidate[0];
            $da = $color[1] - $candidate[1];
            $db = $color[2] - $candidate[2];
            $distance = $dL * $dL + $da * $da + $db * $db;
            if ($distance < $bestDistance) {
                $bestDistance = $distance;
                $nearest = (int) $index;
            }
        }
        return $nearest;
    }

    /** @return list<array{0: int, 1: int, 2: int}> */
    public static function standardAnsi16Palette(): array
    {
        return self::ANSI16_RGB;
    }

    /** @return list<array{0: int, 1: int, 2: int}> */
    public static function standardXterm256Palette(): array
    {
        if (self::$xterm256Rgb === null) {
            $palette = self::ANSI16_RGB;
            $levels = [0, 95, 135, 175, 215, 255];
            foreach ($levels as $red) {
                foreach ($levels as $green) {
                    foreach ($levels as $blue) {
                        $palette[] = [$red, $green, $blue];
                    }
                }
            }
            for ($index = 0; $index < 24; $index++) {
                $gray = 8 + 10 * $index;
                $palette[] = [$gray, $gray, $gray];
            }
            self::$xterm256Rgb = $palette;
        }
        return self::$xterm256Rgb;
    }

    public static function rgbTo16(int $red, int $green, int $blue): int
    {
        self::$ansi16Oklab ??= self::paletteToOklab(self::ANSI16_RGB);
        return self::nearestPaletteIndex($red, $green, $blue, self::$ansi16Oklab);
    }

    public static function rgbTo256(int $red, int $green, int $blue): int
    {
        self::$xterm256Oklab ??= self::paletteToOklab(self::standardXterm256Palette());
        return self::nearestPaletteIndex($red, $green, $blue, self::$xterm256Oklab);
    }

    private static function requireRgbFinite(string $space, float $red, float $green, float $blue): void
    {
        self::requireFinite($space . ' red', $red);
        self::requireFinite($space . ' green', $green);
        self::requireFinite($space . ' blue', $blue);
    }
}
