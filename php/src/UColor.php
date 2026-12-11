<?php

declare(strict_types=1);

namespace UColor;

/**
 * Immutable color stored as XYZ D65 doubles plus normalized alpha.
 * Integer sRGB, hex and ANSI methods are clipped convenience views.
 */
final class UColor implements \Stringable
{
    private const ESC = "\033[";
    private const RESET_SEQ = "\033[0m";

    private static ColorMode $currentMode = ColorMode::AUTO;
    private static ?TerminalPalette $terminalPalette = null;

    private function __construct(
        private readonly float $x,
        private readonly float $y,
        private readonly float $z,
        float $alpha,
    ) {
        ColorConvert::requireFinite('XYZ D65 X', $x);
        ColorConvert::requireFinite('XYZ D65 Y', $y);
        ColorConvert::requireFinite('XYZ D65 Z', $z);
        ColorConvert::requireFinite('Alpha', $alpha);
        $this->alpha = ColorConvert::clamp($alpha, 0.0, 1.0);
        [$red, $green, $blue] = ColorConvert::xyzD65ToSrgb($x, $y, $z);
        $this->red = $red;
        $this->green = $green;
        $this->blue = $blue;
        $this->alphaByte = (int) round($this->alpha * 255.0, 0, PHP_ROUND_HALF_UP);
    }

    private readonly float $alpha;
    private readonly int $red;
    private readonly int $green;
    private readonly int $blue;
    private readonly int $alphaByte;

    public static function rgb(int $red, int $green, int $blue): self
    {
        return self::rgba($red, $green, $blue, 255);
    }

    /** Creates an sRGB color with all integer channels clamped to [0, 255]. */
    public static function rgba(int $red, int $green, int $blue, int $alpha): self
    {
        $red = self::clampByte($red);
        $green = self::clampByte($green);
        $blue = self::clampByte($blue);
        $alpha = self::clampByte($alpha);
        [$x, $y, $z] = ColorConvert::srgbToXyz($red / 255.0, $green / 255.0, $blue / 255.0);
        return new self($x, $y, $z, $alpha / 255.0);
    }

    /** Accepts #RGB, #RGBA, #RRGGBB or CSS-style #RRGGBBAA. */
    public static function hex(string $hex): self
    {
        $value = str_starts_with($hex, '#') ? substr($hex, 1) : $hex;
        $length = strlen($value);
        if ($length === 3 || $length === 4) {
            $expanded = '';
            for ($index = 0; $index < $length; $index++) {
                $expanded .= $value[$index] . $value[$index];
            }
            $value = $expanded;
        }
        if (strlen($value) === 6) {
            $value .= 'FF';
        }
        if (strlen($value) !== 8 || !preg_match('/\A[0-9A-Fa-f]{8}\z/D', $value)) {
            throw new \InvalidArgumentException('Invalid hex color: ' . $hex);
        }
        return self::rgba(
            hexdec(substr($value, 0, 2)),
            hexdec(substr($value, 2, 2)),
            hexdec(substr($value, 4, 2)),
            hexdec(substr($value, 6, 2)),
        );
    }

    public static function css(string $value): self
    {
        return CssColorParser::parse($value);
    }

    /** HSL hue is in degrees; saturation and lightness are percentages. */
    public static function hsl(float $hue, float $saturation, float $lightness): self
    {
        return self::hsla($hue, $saturation, $lightness, 1.0);
    }

    public static function hsla(float $hue, float $saturation, float $lightness, float $alpha): self
    {
        [$red, $green, $blue] = ColorConvert::hslToSrgb($hue, $saturation, $lightness);
        return self::srgb($red, $green, $blue, $alpha);
    }

    /** Encoded sRGB channels; extended-range values are preserved. */
    public static function srgb(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::srgbToXyz($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    /** Linear-light sRGB channels; extended-range values are preserved. */
    public static function linearSrgb(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        foreach ([['Linear sRGB red', $red], ['Linear sRGB green', $green], ['Linear sRGB blue', $blue]] as [$label, $value]) {
            ColorConvert::requireFinite($label, $value);
        }
        [$x, $y, $z] = ColorConvert::linearSrgbToXyz($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    /** Creates an sRGB color from hue, whiteness and blackness percentages. */
    public static function hwb(float $hue, float $whiteness, float $blackness): self
    {
        return self::hwba($hue, $whiteness, $blackness, 1.0);
    }

    public static function hwba(float $hue, float $whiteness, float $blackness, float $alpha): self
    {
        ColorConvert::requireFinite('Hue', $hue);
        ColorConvert::requireFinite('Whiteness', $whiteness);
        ColorConvert::requireFinite('Blackness', $blackness);
        $white = ColorConvert::clamp($whiteness, 0.0, 100.0) / 100.0;
        $black = ColorConvert::clamp($blackness, 0.0, 100.0) / 100.0;
        $total = $white + $black;
        if ($total >= 1.0) {
            $gray = $white / $total;
            return self::srgb($gray, $gray, $gray, $alpha);
        }
        [$red, $green, $blue] = ColorConvert::hslToSrgb($hue, 100.0, 50.0);
        $scale = 1.0 - $total;
        return self::srgb(
            $red * $scale + $white,
            $green * $scale + $white,
            $blue * $scale + $white,
            $alpha,
        );
    }

    public static function oklab(float $lightness, float $a, float $b): self
    {
        [$x, $y, $z] = ColorConvert::oklabToXyzD65($lightness, $a, $b);
        return new self($x, $y, $z, 1.0);
    }

    public static function oklaba(float $lightness, float $a, float $b, float $alpha): self
    {
        [$x, $y, $z] = ColorConvert::oklabToXyzD65($lightness, $a, $b);
        return new self($x, $y, $z, $alpha);
    }

    public static function oklch(float $lightness, float $chroma, float $hue): self
    {
        [$x, $y, $z] = ColorConvert::oklchToXyzD65($lightness, $chroma, $hue);
        return new self($x, $y, $z, 1.0);
    }

    public static function oklcha(float $lightness, float $chroma, float $hue, float $alpha): self
    {
        [$x, $y, $z] = ColorConvert::oklchToXyzD65($lightness, $chroma, $hue);
        return new self($x, $y, $z, $alpha);
    }

    public static function lab(float $lightness, float $a, float $b): self
    {
        [$x, $y, $z] = ColorConvert::labToXyzD65($lightness, $a, $b);
        return new self($x, $y, $z, 1.0);
    }

    public static function laba(float $lightness, float $a, float $b, float $alpha): self
    {
        [$x, $y, $z] = ColorConvert::labToXyzD65($lightness, $a, $b);
        return new self($x, $y, $z, $alpha);
    }

    public static function lch(float $lightness, float $chroma, float $hue): self
    {
        [$x, $y, $z] = ColorConvert::lchToXyzD65($lightness, $chroma, $hue);
        return new self($x, $y, $z, 1.0);
    }

    public static function lcha(float $lightness, float $chroma, float $hue, float $alpha): self
    {
        [$x, $y, $z] = ColorConvert::lchToXyzD65($lightness, $chroma, $hue);
        return new self($x, $y, $z, $alpha);
    }

    /** Generic device-independent CMYK preview; percentages are clamped to [0, 100]. */
    public static function cmyk(float $cyan, float $magenta, float $yellow, float $key, ?ColorSpace $profile = null): self
    {
        if ($profile !== null) {
            self::requireCmykColorSpace($profile);
            return self::fromColorSpace($profile, self::normalizedCmyk($cyan, $magenta, $yellow, $key));
        }
        [$red, $green, $blue] = ColorConvert::cmykToSrgb($cyan, $magenta, $yellow, $key);
        return self::srgb($red, $green, $blue);
    }

    public static function cmyka(
        float $cyan,
        float $magenta,
        float $yellow,
        float $key,
        float $alpha,
        ?ColorSpace $profile = null,
    ): self {
        if ($profile !== null) {
            self::requireCmykColorSpace($profile);
            return self::fromColorSpace($profile, self::normalizedCmyk($cyan, $magenta, $yellow, $key), $alpha);
        }
        [$red, $green, $blue] = ColorConvert::cmykToSrgb($cyan, $magenta, $yellow, $key);
        return self::srgb($red, $green, $blue, $alpha);
    }

    public static function displayP3(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::displayP3ToXyz($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    public static function linearDisplayP3(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::linearDisplayP3ToXyz($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    public static function a98Rgb(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::a98RgbToXyzD65($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    public static function rec2020(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::rec2020RgbToXyzD65($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    public static function proPhotoRgb(float $red, float $green, float $blue, float $alpha = 1.0): self
    {
        [$x, $y, $z] = ColorConvert::proPhotoRgbToXyzD65($red, $green, $blue);
        return new self($x, $y, $z, $alpha);
    }

    public static function xyzD65(float $x, float $y, float $z, float $alpha = 1.0): self
    {
        return new self($x, $y, $z, $alpha);
    }

    public static function xyzD50(float $x, float $y, float $z, float $alpha = 1.0): self
    {
        [$x65, $y65, $z65] = ColorConvert::xyzD50ToD65($x, $y, $z);
        return new self($x65, $y65, $z65, $alpha);
    }

    /** Internal/public bridge used by the CSS parser and custom color-space adapters. */
    public static function fromXyzD65(float $x, float $y, float $z, float $alpha = 1.0): self
    {
        return new self($x, $y, $z, $alpha);
    }

    /** Create a color through a caller-supplied native color-space adapter. */
    public static function fromColorSpace(ColorSpace $colorSpace, array $components, float $alpha = 1.0): self
    {
        self::validateComponents($components, $colorSpace->numComponents(), $colorSpace->name());
        $xyzD50 = array_values($colorSpace->toXyzD50(array_values($components)));
        self::validateComponents($xyzD50, 3, 'ColorSpace.toXyzD50');
        [$x, $y, $z] = ColorConvert::xyzD50ToD65(
            (float) $xyzD50[0],
            (float) $xyzD50[1],
            (float) $xyzD50[2],
        );
        return new self($x, $y, $z, $alpha);
    }

    /** Convert to a caller-supplied native color-space adapter. */
    public function toColorSpace(ColorSpace $colorSpace): array
    {
        $xyzD50 = ColorConvert::xyzD65ToD50($this->x, $this->y, $this->z);
        $components = $colorSpace->fromXyzD50($xyzD50);
        self::validateComponents($components, $colorSpace->numComponents(), $colorSpace->name());
        return array_map(static fn (int|float $value): float => (float) $value, array_values($components));
    }

    /** @return array{0: int, 1: int, 2: int} */
    public function toRgb(): array
    {
        return [$this->red, $this->green, $this->blue];
    }

    /** @return array{0: int, 1: int, 2: int, 3: int} */
    public function toRgba(): array
    {
        return [$this->red, $this->green, $this->blue, $this->alphaByte];
    }

    public function alpha(): float
    {
        return $this->alpha;
    }

    /** Encoded sRGB coordinates, including values outside the display gamut. */
    public function toSrgb(): array
    {
        return ColorConvert::xyzD65ToSrgbEncoded($this->x, $this->y, $this->z);
    }

    /** Linear-light sRGB coordinates without gamut clipping. */
    public function toLinearSrgb(): array
    {
        return ColorConvert::xyzD65ToLinearSrgb($this->x, $this->y, $this->z);
    }

    /** @return array{0: float, 1: float, 2: float} */
    public function toXyzD65(): array
    {
        return [$this->x, $this->y, $this->z];
    }

    public function toXyzD50(): array
    {
        return ColorConvert::xyzD65ToD50($this->x, $this->y, $this->z);
    }

    public function toHex(): string
    {
        return sprintf('#%02X%02X%02X', $this->red, $this->green, $this->blue);
    }

    public function toHexWithAlpha(): string
    {
        return sprintf('#%02X%02X%02X%02X', $this->red, $this->green, $this->blue, $this->alphaByte);
    }

    public function toHsl(): array
    {
        [$red, $green, $blue] = $this->toSrgb();
        return ColorConvert::rgbToHsl(
            ColorConvert::clamp($red, 0.0, 1.0),
            ColorConvert::clamp($green, 0.0, 1.0),
            ColorConvert::clamp($blue, 0.0, 1.0),
        );
    }

    public function toLinearDisplayP3(): array
    {
        return ColorConvert::xyzD65ToLinearDisplayP3($this->x, $this->y, $this->z);
    }

    public function toDisplayP3(): array
    {
        return ColorConvert::xyzD65ToDisplayP3($this->x, $this->y, $this->z);
    }

    public function toA98Rgb(): array
    {
        return ColorConvert::xyzD65ToA98Rgb($this->x, $this->y, $this->z);
    }

    public function toRec2020(): array
    {
        return ColorConvert::xyzD65ToRec2020($this->x, $this->y, $this->z);
    }

    public function toProPhotoRgb(): array
    {
        return ColorConvert::xyzD65ToProPhotoRgb($this->x, $this->y, $this->z);
    }

    public function toOklab(): array
    {
        return ColorConvert::xyzD65ToOklab($this->x, $this->y, $this->z);
    }

    public function toOklch(): array
    {
        return ColorConvert::xyzD65ToOklch($this->x, $this->y, $this->z);
    }

    public function toLab(): array
    {
        return ColorConvert::xyzD65ToLab($this->x, $this->y, $this->z);
    }

    public function toLch(): array
    {
        [$lightness, $a, $b] = $this->toLab();
        $chroma = hypot($a, $b);
        $hue = $chroma < 1.0e-12 ? 0.0 : rad2deg(atan2($b, $a));
        if ($hue < 0.0) {
            $hue += 360.0;
        }
        return [$lightness, $chroma, $hue];
    }

    /** Approximate CMYK percentages from the clipped sRGB view, or via 4-channel adapter. */
    public function toCmyk(?ColorSpace $profile = null): array
    {
        if ($profile !== null) {
            self::requireCmykColorSpace($profile);
            return array_map(
                static fn (float $value): float => $value * 100.0,
                $this->toColorSpace($profile),
            );
        }
        [$red, $green, $blue] = $this->toSrgb();
        return ColorConvert::rgbToCmyk(
            ColorConvert::clamp($red, 0.0, 1.0),
            ColorConvert::clamp($green, 0.0, 1.0),
            ColorConvert::clamp($blue, 0.0, 1.0),
        );
    }

    /** Alpha-composite in linear-light XYZ D65. */
    public function compositeOn(self $background): self
    {
        $foregroundAlpha = $this->alpha;
        $backgroundAlpha = $background->alpha;
        $outputAlpha = $foregroundAlpha + $backgroundAlpha * (1.0 - $foregroundAlpha);
        if ($outputAlpha === 0.0) {
            return new self(0.0, 0.0, 0.0, 0.0);
        }
        $backgroundWeight = $backgroundAlpha * (1.0 - $foregroundAlpha);
        $x = ($this->x * $foregroundAlpha + $background->x * $backgroundWeight) / $outputAlpha;
        $y = ($this->y * $foregroundAlpha + $background->y * $backgroundWeight) / $outputAlpha;
        $z = ($this->z * $foregroundAlpha + $background->z * $backgroundWeight) / $outputAlpha;
        return new self($x, $y, $z, $outputAlpha);
    }

    /** OKLab interpolation with premultiplied alpha. */
    public function mix(self $other, float $amount): self
    {
        ColorConvert::requireFinite('Mix amount', $amount);
        if ($amount < 0.0 || $amount > 1.0) {
            throw new \InvalidArgumentException('Mix amount must be between 0 and 1');
        }
        if ($amount === 0.0) {
            return $this;
        }
        if ($amount === 1.0) {
            return $other;
        }
        [$firstL, $firstA, $firstB] = $this->toOklab();
        [$secondL, $secondA, $secondB] = $other->toOklab();
        $firstWeight = (1.0 - $amount) * $this->alpha;
        $secondWeight = $amount * $other->alpha;
        $outputAlpha = $firstWeight + $secondWeight;
        if ($outputAlpha === 0.0) {
            return new self(0.0, 0.0, 0.0, 0.0);
        }
        $lightness = ($firstL * $firstWeight + $secondL * $secondWeight) / $outputAlpha;
        $a = ($firstA * $firstWeight + $secondA * $secondWeight) / $outputAlpha;
        $b = ($firstB * $firstWeight + $secondB * $secondWeight) / $outputAlpha;
        [$x, $y, $z] = ColorConvert::oklabToXyzD65($lightness, $a, $b);
        return new self($x, $y, $z, $outputAlpha);
    }

    public function lighten(float $amount): self
    {
        self::checkUnitAmount('Lighten amount', $amount);
        [$lightness, $chroma, $hue] = $this->toOklch();
        [$x, $y, $z] = ColorConvert::oklchToXyzD65(min(1.0, $lightness + $amount), $chroma, $hue);
        return new self($x, $y, $z, $this->alpha);
    }

    public function darken(float $amount): self
    {
        self::checkUnitAmount('Darken amount', $amount);
        [$lightness, $chroma, $hue] = $this->toOklch();
        [$x, $y, $z] = ColorConvert::oklchToXyzD65(max(0.0, $lightness - $amount), $chroma, $hue);
        return new self($x, $y, $z, $this->alpha);
    }

    public function saturate(float $amount): self
    {
        ColorConvert::requireFinite('Saturation amount', $amount);
        [$lightness, $chroma, $hue] = $this->toOklch();
        [$x, $y, $z] = ColorConvert::oklchToXyzD65($lightness, max(0.0, $chroma + $amount), $hue);
        return new self($x, $y, $z, $this->alpha);
    }

    public function relativeLuminance(): float
    {
        $this->requireOpaqueForContrast();
        [$red, $green, $blue] = ColorConvert::xyzD65ToLinearSrgb($this->x, $this->y, $this->z);
        $red = ColorConvert::snapUnit($red);
        $green = ColorConvert::snapUnit($green);
        $blue = ColorConvert::snapUnit($blue);
        return 0.2126 * $red + 0.7152 * $green + 0.0722 * $blue;
    }

    public function contrastRatio(self $other): float
    {
        $first = $this->relativeLuminance();
        $second = $other->relativeLuminance();
        $lighter = max($first, $second);
        $darker = min($first, $second);
        return ($lighter + 0.05) / ($darker + 0.05);
    }

    public function bestTextColor(): self
    {
        $black = self::rgb(0, 0, 0);
        $white = self::rgb(255, 255, 255);
        return $this->contrastRatio($black) >= $this->contrastRatio($white) ? $black : $white;
    }

    /** @return list<self> */
    public static function gradient(self $start, self $end, int $steps): array
    {
        if ($steps < 1) {
            throw new \InvalidArgumentException('steps must be at least 1');
        }
        if ($steps === 1) {
            return [$start];
        }
        $colors = [];
        for ($index = 0; $index < $steps; $index++) {
            $colors[] = $start->mix($end, $index / ($steps - 1));
        }
        return $colors;
    }

    /** @return list<self> */
    public static function rainbow(int $steps): array
    {
        if ($steps < 1) {
            throw new \InvalidArgumentException('steps must be at least 1');
        }
        $colors = [];
        for ($index = 0; $index < $steps; $index++) {
            $colors[] = self::oklch(0.72, 0.16, 360.0 * $index / $steps);
        }
        return $colors;
    }

    public function fg(): string
    {
        $mode = self::effectiveMode();
        if ($mode === ColorMode::NONE) {
            return '';
        }
        $this->requireOpaqueForTerminal();
        if ($mode === ColorMode::COLORS_16) {
            $index = self::getTerminalPalette()->nearest16($this->red, $this->green, $this->blue);
            $code = $index < 8 ? 30 + $index : 90 + $index - 8;
            return self::ESC . $code . 'm';
        }
        if ($mode === ColorMode::COLORS_256) {
            return self::ESC . '38;5;' . self::getTerminalPalette()->nearest256($this->red, $this->green, $this->blue) . 'm';
        }
        return self::ESC . '38;2;' . $this->red . ';' . $this->green . ';' . $this->blue . 'm';
    }

    public function bg(): string
    {
        $mode = self::effectiveMode();
        if ($mode === ColorMode::NONE) {
            return '';
        }
        $this->requireOpaqueForTerminal();
        if ($mode === ColorMode::COLORS_16) {
            $index = self::getTerminalPalette()->nearest16($this->red, $this->green, $this->blue);
            $code = $index < 8 ? 40 + $index : 100 + $index - 8;
            return self::ESC . $code . 'm';
        }
        if ($mode === ColorMode::COLORS_256) {
            return self::ESC . '48;5;' . self::getTerminalPalette()->nearest256($this->red, $this->green, $this->blue) . 'm';
        }
        return self::ESC . '48;2;' . $this->red . ';' . $this->green . ';' . $this->blue . 'm';
    }

    public function wrap(string $text): string
    {
        if (self::effectiveMode() === ColorMode::NONE) {
            return $text;
        }
        return $this->fg() . $text . self::RESET_SEQ;
    }

    public function wrapBg(string $text): string
    {
        if (self::effectiveMode() === ColorMode::NONE) {
            return $text;
        }
        return $this->bg() . $text . self::RESET_SEQ;
    }

    public function bold(): StyledColor { return (new StyledColor($this, null))->bold(); }
    public function dim(): StyledColor { return (new StyledColor($this, null))->dim(); }
    public function italic(): StyledColor { return (new StyledColor($this, null))->italic(); }
    public function underline(): StyledColor { return (new StyledColor($this, null))->underline(); }
    public function blink(): StyledColor { return (new StyledColor($this, null))->blink(); }
    public function reverse(): StyledColor { return (new StyledColor($this, null))->reverse(); }
    public function strikethrough(): StyledColor { return (new StyledColor($this, null))->strikethrough(); }

    public function on(self $background): StyledColor
    {
        return new StyledColor($this, $background);
    }

    public function print(string $text): void
    {
        echo $this->wrap($text);
    }

    public function println(string $text): void
    {
        echo $this->wrap($text) . PHP_EOL;
    }

    public function printf(string $format, mixed ...$arguments): void
    {
        echo $this->wrap(sprintf($format, ...$arguments));
    }

    /** Write wrapped text to an open PHP stream resource. */
    public function printTo(mixed $stream, string $text): void
    {
        if (!is_resource($stream)) {
            throw new \InvalidArgumentException('Output must be an open stream resource');
        }
        if (fwrite($stream, $this->wrap($text)) === false) {
            throw new \RuntimeException('Could not write UColor output');
        }
    }

    public static function reset(): string
    {
        return self::RESET_SEQ;
    }

    public static function strip(?string $text): ?string
    {
        return TerminalText::strip($text);
    }

    public static function visibleLength(string $text): int
    {
        return TerminalText::visibleLength($text);
    }

    public static function escapeAnsi(string $text): string
    {
        return TerminalText::escapeControls($text);
    }

    public static function link(string $text, string $url): string
    {
        return TerminalText::link($text, $url, self::effectiveMode() !== ColorMode::NONE);
    }

    /** @return list<string> */
    public static function cssColorNames(): array
    {
        return CssColors::names();
    }

    public static function forceMode(ColorMode $mode): void
    {
        self::$currentMode = $mode;
    }

    public static function setTerminalPalette(TerminalPalette $palette): void
    {
        self::$terminalPalette = $palette;
    }

    public static function resetTerminalPalette(): void
    {
        self::$terminalPalette = TerminalPalette::standard();
    }

    public static function getTerminalPalette(): TerminalPalette
    {
        return self::$terminalPalette ??= TerminalPalette::standard();
    }

    public static function isSupported(): bool
    {
        return self::effectiveMode() !== ColorMode::NONE;
    }

    public static function is24BitSupported(): bool
    {
        return self::effectiveMode() === ColorMode::TRUE_COLOR;
    }

    public static function effectiveMode(): ColorMode
    {
        if (self::$currentMode !== ColorMode::AUTO) {
            return self::$currentMode;
        }
        $hasConsole = defined('STDOUT') && function_exists('stream_isatty') && @stream_isatty(STDOUT);
        $environment = getenv();
        return self::detectMode($hasConsole, is_array($environment) ? $environment : []);
    }

    /** Deterministic counterpart of the Java terminal capability detector. */
    public static function detectMode(bool $hasConsole, array $environment): ColorMode
    {
        $noColor = $environment['NO_COLOR'] ?? null;
        if ($noColor !== null && (string) $noColor !== '') {
            return ColorMode::NONE;
        }
        if (array_key_exists('FORCE_COLOR', $environment)) {
            return self::forceColorMode($environment['FORCE_COLOR'] === null ? null : (string) $environment['FORCE_COLOR']);
        }
        if (!$hasConsole) {
            return ColorMode::NONE;
        }
        $term = isset($environment['TERM']) ? strtolower((string) $environment['TERM']) : null;
        if ($term === 'dumb') {
            return ColorMode::NONE;
        }
        $colorTerm = isset($environment['COLORTERM']) ? strtolower((string) $environment['COLORTERM']) : null;
        if ($colorTerm === 'truecolor' || $colorTerm === '24bit') {
            return ColorMode::TRUE_COLOR;
        }
        if ($term !== null && str_contains($term, '256color')) {
            return ColorMode::COLORS_256;
        }
        return ColorMode::COLORS_16;
    }

    private static function forceColorMode(?string $value): ColorMode
    {
        if ($value === null) {
            return ColorMode::TRUE_COLOR;
        }
        return match (strtolower(trim($value))) {
            '0', 'false', 'off', 'none', 'never' => ColorMode::NONE,
            '1' => ColorMode::COLORS_16,
            '2' => ColorMode::COLORS_256,
            '3' => ColorMode::TRUE_COLOR,
            default => ColorMode::TRUE_COLOR,
        };
    }

    private static function clampByte(int $value): int
    {
        return max(0, min(255, $value));
    }

    /** @return list<float> */
    private static function normalizedCmyk(float $cyan, float $magenta, float $yellow, float $key): array
    {
        $values = [];
        foreach ([['Cyan', $cyan], ['Magenta', $magenta], ['Yellow', $yellow], ['Key', $key]] as [$label, $value]) {
            ColorConvert::requireFinite($label, $value);
            $values[] = ColorConvert::clamp($value, 0.0, 100.0) / 100.0;
        }
        return $values;
    }

    private static function requireCmykColorSpace(ColorSpace $profile): void
    {
        if ($profile->numComponents() !== 4) {
            throw new \InvalidArgumentException('Color-space adapter must have four-component CMYK color space');
        }
    }

    /** @param array<int, mixed> $components */
    private static function validateComponents(array $components, int $expected, string $label): void
    {
        if (count($components) !== $expected) {
            throw new \InvalidArgumentException(sprintf('Expected %d components for %s', $expected, $label));
        }
        foreach ($components as $index => $component) {
            if ((!is_float($component) && !is_int($component)) || !is_finite((float) $component)) {
                throw new \InvalidArgumentException(sprintf('%s component %d must be finite numeric data', $label, $index));
            }
        }
    }

    private static function checkUnitAmount(string $name, float $amount): void
    {
        ColorConvert::requireFinite($name, $amount);
        if ($amount < 0.0 || $amount > 1.0) {
            throw new \InvalidArgumentException($name . ' must be between 0 and 1');
        }
    }

    public function requireOpaqueForTerminal(): void
    {
        if ($this->alpha !== 1.0) {
            throw new \LogicException('ANSI terminals do not support alpha; composite this color over an opaque color first');
        }
    }

    public function requireOpaqueForContrast(): void
    {
        if ($this->alpha !== 1.0) {
            throw new \LogicException('WCAG contrast requires opaque colors; composite this color over an opaque color first');
        }
    }

    public function isOpaque(): bool
    {
        return $this->alpha === 1.0;
    }

    public function getRed(): int { return $this->red; }
    public function getGreen(): int { return $this->green; }
    public function getBlue(): int { return $this->blue; }
    public function getAlphaByte(): int { return $this->alphaByte; }

    public function toString(): string
    {
        if ($this->isSrgbEquivalent()) {
            if ($this->alpha === 1.0) {
                return sprintf('UColor(r=%d, g=%d, b=%d)', $this->red, $this->green, $this->blue);
            }
            return sprintf(
                'UColor(r=%d, g=%d, b=%d, alpha=%s)',
                $this->red,
                $this->green,
                $this->blue,
                self::doubleString($this->alpha),
            );
        }
        return sprintf(
            'UColor(xyzD65=(%s, %s, %s), rgba=(%d, %d, %d), alpha=%s)',
            self::doubleString($this->x),
            self::doubleString($this->y),
            self::doubleString($this->z),
            $this->red,
            $this->green,
            $this->blue,
            self::doubleString($this->alpha),
        );
    }

    public function __toString(): string
    {
        return $this->toString();
    }

    public function equals(mixed $other): bool
    {
        return $other instanceof self
            && self::sameDouble($this->x, $other->x)
            && self::sameDouble($this->y, $other->y)
            && self::sameDouble($this->z, $other->z)
            && self::sameDouble($this->alpha, $other->alpha);
    }

    /** Stable 32-bit hash following Java's Double.hashCode composition. */
    public function hashCode(): int
    {
        $hash = self::javaDoubleHash($this->x);
        $hash = self::int32($hash * 31 + self::javaDoubleHash($this->y));
        $hash = self::int32($hash * 31 + self::javaDoubleHash($this->z));
        return self::int32($hash * 31 + self::javaDoubleHash($this->alpha));
    }

    private function isSrgbEquivalent(): bool
    {
        [$x, $y, $z] = ColorConvert::srgbToXyz($this->red / 255.0, $this->green / 255.0, $this->blue / 255.0);
        return self::sameDouble($this->x, $x)
            && self::sameDouble($this->y, $y)
            && self::sameDouble($this->z, $z);
    }

    private static function sameDouble(float $first, float $second): bool
    {
        return pack('E', $first) === pack('E', $second);
    }

    private static function javaDoubleHash(float $value): int
    {
        $words = unpack('Nhigh/Nlow', pack('E', $value));
        $hash = (($words['high'] ^ $words['low']) & 0xFFFFFFFF);
        return $hash > 0x7FFFFFFF ? $hash - 0x100000000 : $hash;
    }

    private static function int32(int $value): int
    {
        $value &= 0xFFFFFFFF;
        return $value > 0x7FFFFFFF ? $value - 0x100000000 : $value;
    }

    private static function doubleString(float $value): string
    {
        $encoded = json_encode($value, JSON_PRESERVE_ZERO_FRACTION | JSON_THROW_ON_ERROR);
        return str_replace('e', 'E', $encoded);
    }
}
