<?php

declare(strict_types=1);

namespace UColor;

/** Parser for UColor's supported static CSS Color 4 values. */
final class CssColorParser
{
    private function __construct()
    {
    }

    public static function parse(string $input): UColor
    {
        $value = trim($input);
        if ($value === '') {
            throw new \InvalidArgumentException('CSS color cannot be empty');
        }
        if ($value[0] === '#') {
            return UColor::hex($value);
        }

        $open = strpos($value, '(');
        if ($open !== false && $open > 0 && str_ends_with($value, ')')) {
            $function = strtolower(trim(substr($value, 0, $open)));
            $body = trim(substr($value, $open + 1, -1));
            return match ($function) {
                'rgb', 'rgba' => self::parseRgb($body),
                'hsl', 'hsla' => self::parseHsl($body),
                'hwb' => self::parseHwb($body),
                'lab' => self::parseLab($body),
                'lch' => self::parseLch($body),
                'oklab' => self::parseOklab($body),
                'oklch' => self::parseOklch($body),
                'color' => self::parseColor($body),
                default => throw new \InvalidArgumentException('Unsupported CSS color function: ' . $function),
            };
        }

        if (strtolower($value) === 'transparent') {
            return UColor::rgba(0, 0, 0, 0);
        }
        return UColor::rgb(...CssColors::get($value));
    }

    private static function parseRgb(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $red = self::rgbChannel(self::parseNumber($arguments['channels'][0]));
        $green = self::rgbChannel(self::parseNumber($arguments['channels'][1]));
        $blue = self::rgbChannel(self::parseNumber($arguments['channels'][2]));
        return UColor::srgb($red, $green, $blue, self::alpha($arguments['alpha']));
    }

    private static function parseHsl(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $hue = self::parseAngle($arguments['channels'][0]);
        $saturation = self::parseNumber($arguments['channels'][1])['value'];
        $lightness = self::parseNumber($arguments['channels'][2])['value'];
        [$red, $green, $blue] = ColorConvert::hslToSrgb($hue, $saturation, $lightness);
        return UColor::srgb($red, $green, $blue, self::alpha($arguments['alpha']));
    }

    private static function parseHwb(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $hue = self::parseAngle($arguments['channels'][0]);
        $white = ColorConvert::clamp(self::parseNumber($arguments['channels'][1])['value'] / 100.0, 0.0, 1.0);
        $black = ColorConvert::clamp(self::parseNumber($arguments['channels'][2])['value'] / 100.0, 0.0, 1.0);
        $total = $white + $black;
        if ($total >= 1.0) {
            $gray = $white / $total;
            return UColor::srgb($gray, $gray, $gray, self::alpha($arguments['alpha']));
        }
        [$red, $green, $blue] = ColorConvert::hslToSrgb($hue, 100.0, 50.0);
        $scale = 1.0 - $total;
        return UColor::srgb(
            $red * $scale + $white,
            $green * $scale + $white,
            $blue * $scale + $white,
            self::alpha($arguments['alpha']),
        );
    }

    private static function parseOklab(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $lightness = self::normalizedLightness(self::parseNumber($arguments['channels'][0]));
        $a = self::okAxis(self::parseNumber($arguments['channels'][1]));
        $b = self::okAxis(self::parseNumber($arguments['channels'][2]));
        [$x, $y, $z] = ColorConvert::oklabToXyzD65($lightness, $a, $b);
        return UColor::fromXyzD65($x, $y, $z, self::alpha($arguments['alpha']));
    }

    private static function parseOklch(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $lightness = self::normalizedLightness(self::parseNumber($arguments['channels'][0]));
        $chromaNumber = self::parseNumber($arguments['channels'][1]);
        $chroma = $chromaNumber['percent'] ? $chromaNumber['value'] * 0.004 : $chromaNumber['value'];
        $hue = self::parseAngle($arguments['channels'][2]);
        [$x, $y, $z] = ColorConvert::oklchToXyzD65($lightness, $chroma, $hue);
        return UColor::fromXyzD65($x, $y, $z, self::alpha($arguments['alpha']));
    }

    private static function parseLab(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $lightness = self::parseNumber($arguments['channels'][0])['value'];
        $aValue = self::parseNumber($arguments['channels'][1]);
        $bValue = self::parseNumber($arguments['channels'][2]);
        $a = $aValue['percent'] ? $aValue['value'] * 1.25 : $aValue['value'];
        $b = $bValue['percent'] ? $bValue['value'] * 1.25 : $bValue['value'];
        [$x, $y, $z] = ColorConvert::labToXyzD65($lightness, $a, $b);
        return UColor::fromXyzD65($x, $y, $z, self::alpha($arguments['alpha']));
    }

    private static function parseLch(string $body): UColor
    {
        $arguments = self::arguments($body, 3);
        $lightness = self::parseNumber($arguments['channels'][0])['value'];
        $chromaValue = self::parseNumber($arguments['channels'][1]);
        $chroma = $chromaValue['percent'] ? $chromaValue['value'] * 1.5 : $chromaValue['value'];
        $hue = self::parseAngle($arguments['channels'][2]);
        [$x, $y, $z] = ColorConvert::lchToXyzD65($lightness, $chroma, $hue);
        return UColor::fromXyzD65($x, $y, $z, self::alpha($arguments['alpha']));
    }

    private static function parseColor(string $body): UColor
    {
        $parsed = self::profileArguments($body);
        $red = self::normalizedChannel(self::parseNumber($parsed['channels'][0]));
        $green = self::normalizedChannel(self::parseNumber($parsed['channels'][1]));
        $blue = self::normalizedChannel(self::parseNumber($parsed['channels'][2]));
        $xyz = match ($parsed['profile']) {
            'srgb' => ColorConvert::srgbToXyz($red, $green, $blue),
            'srgb-linear' => ColorConvert::linearSrgbToXyz($red, $green, $blue),
            'display-p3' => ColorConvert::displayP3ToXyz($red, $green, $blue),
            'a98-rgb' => ColorConvert::a98RgbToXyzD65($red, $green, $blue),
            'rec2020' => ColorConvert::rec2020RgbToXyzD65($red, $green, $blue),
            'prophoto-rgb' => ColorConvert::proPhotoRgbToXyzD65($red, $green, $blue),
            'xyz', 'xyz-d65' => [$red, $green, $blue],
            'xyz-d50' => ColorConvert::xyzD50ToD65($red, $green, $blue),
            default => throw new \InvalidArgumentException('Unsupported CSS color() profile: ' . $parsed['profile']),
        };
        return UColor::fromXyzD65($xyz[0], $xyz[1], $xyz[2], self::alpha($parsed['alpha']));
    }

    /** @return array{channels: list<string>, alpha: ?string} */
    private static function arguments(string $body, int $channelCount): array
    {
        $slash = explode('/', $body);
        if (count($slash) > 2) {
            throw new \InvalidArgumentException('CSS color has more than one alpha separator');
        }
        $channels = self::tokens($slash[0]);
        $alpha = count($slash) === 2 ? self::singleToken($slash[1], 'alpha') : null;
        if ($alpha === null && count($channels) === $channelCount + 1) {
            $alpha = $channels[$channelCount];
            $channels = array_slice($channels, 0, $channelCount);
        }
        if (count($channels) !== $channelCount) {
            throw new \InvalidArgumentException('Expected ' . $channelCount . ' CSS color channels');
        }
        return ['channels' => array_values($channels), 'alpha' => $alpha];
    }

    /** @return array{profile: string, channels: list<string>, alpha: ?string} */
    private static function profileArguments(string $body): array
    {
        $slash = explode('/', $body);
        if (count($slash) > 2) {
            throw new \InvalidArgumentException('CSS color has more than one alpha separator');
        }
        $values = self::tokens($slash[0]);
        if ($values === []) {
            throw new \InvalidArgumentException('CSS color() requires a profile name');
        }
        $profile = strtolower(array_shift($values));
        $channels = array_values($values);
        $alpha = count($slash) === 2 ? self::singleToken($slash[1], 'alpha') : null;
        if ($alpha === null && count($channels) === 4) {
            $alpha = $channels[3];
            $channels = array_slice($channels, 0, 3);
        }
        if (count($channels) !== 3) {
            throw new \InvalidArgumentException('color() requires a profile and three channels');
        }
        return ['profile' => $profile, 'channels' => $channels, 'alpha' => $alpha];
    }

    /** @return list<string> */
    private static function tokens(string $value): array
    {
        $value = trim($value);
        if ($value === '') {
            return [];
        }
        $tokens = preg_split('/[,\s]+/u', $value, -1, PREG_SPLIT_NO_EMPTY);
        if ($tokens === false) {
            throw new \InvalidArgumentException('CSS color must be valid UTF-8');
        }
        return array_values($tokens);
    }

    private static function singleToken(string $value, string $label): string
    {
        $tokens = self::tokens($value);
        if (count($tokens) !== 1) {
            throw new \InvalidArgumentException('Expected one ' . $label . ' value');
        }
        return $tokens[0];
    }

    /** @return array{value: float, percent: bool} */
    private static function parseNumber(string $token): array
    {
        $value = strtolower(trim($token));
        if ($value === 'none') {
            return ['value' => 0.0, 'percent' => false];
        }
        $percent = str_ends_with($value, '%');
        $number = $percent ? substr($value, 0, -1) : $value;
        if (!preg_match('/^[+-]?(?:(?:[0-9]+(?:\.[0-9]*)?)|(?:\.[0-9]+))(?:[eE][+-]?[0-9]+)?$/D', $number)) {
            throw new \InvalidArgumentException('Invalid CSS color number: ' . $token);
        }
        $parsed = (float) $number;
        if (!is_finite($parsed)) {
            throw new \InvalidArgumentException('CSS color channel must be finite: ' . $token);
        }
        return ['value' => $parsed, 'percent' => $percent];
    }

    private static function parseAngle(string $token): float
    {
        $value = strtolower(trim($token));
        foreach ([
            'deg' => 1.0,
            'grad' => 0.9,
            'rad' => 180.0 / M_PI,
            'turn' => 360.0,
        ] as $unit => $multiplier) {
            if (str_ends_with($value, $unit)) {
                return self::parseNumeric(substr($value, 0, -strlen($unit))) * $multiplier;
            }
        }
        $angle = self::parseNumber($value);
        if ($angle['percent']) {
            throw new \InvalidArgumentException('Hue angles cannot be percentages');
        }
        return $angle['value'];
    }

    private static function parseNumeric(string $value): float
    {
        $value = trim($value);
        if (!preg_match('/^[+-]?(?:(?:[0-9]+(?:\.[0-9]*)?)|(?:\.[0-9]+))(?:[eE][+-]?[0-9]+)?$/D', $value)) {
            throw new \InvalidArgumentException('Invalid CSS angle: ' . $value);
        }
        $parsed = (float) $value;
        if (!is_finite($parsed)) {
            throw new \InvalidArgumentException('CSS angle must be finite');
        }
        return $parsed;
    }

    /** @param array{value: float, percent: bool} $value */
    private static function normalizedLightness(array $value): float
    {
        return $value['percent'] ? $value['value'] / 100.0 : $value['value'];
    }

    /** @param array{value: float, percent: bool} $value */
    private static function okAxis(array $value): float
    {
        return $value['percent'] ? $value['value'] * 0.004 : $value['value'];
    }

    /** @param array{value: float, percent: bool} $value */
    private static function normalizedChannel(array $value): float
    {
        return $value['percent'] ? $value['value'] / 100.0 : $value['value'];
    }

    /** @param array{value: float, percent: bool} $value */
    private static function rgbChannel(array $value): float
    {
        $normalized = $value['percent'] ? $value['value'] / 100.0 : $value['value'] / 255.0;
        return ColorConvert::clamp($normalized, 0.0, 1.0);
    }

    private static function alpha(?string $token): float
    {
        if ($token === null) {
            return 1.0;
        }
        $value = self::parseNumber($token);
        $alpha = $value['percent'] ? $value['value'] / 100.0 : $value['value'];
        return ColorConvert::clamp($alpha, 0.0, 1.0);
    }
}
