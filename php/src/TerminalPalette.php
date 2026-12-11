<?php

declare(strict_types=1);

namespace UColor;

/** Immutable custom ANSI 16-color and xterm 256-color quantization tables. */
final class TerminalPalette
{
    /** @var list<array{0: int, 1: int, 2: int}> */
    private array $colors16;
    /** @var list<array{0: int, 1: int, 2: int}> */
    private array $colors256;
    /** @var list<array{0: float, 1: float, 2: float}> */
    private array $colors16Oklab;
    /** @var list<array{0: float, 1: float, 2: float}> */
    private array $colors256Oklab;
    private static ?self $standard = null;

    /** @param array<int, array<int, int>> $colors16 @param array<int, array<int, int>> $colors256 */
    private function __construct(array $colors16, array $colors256)
    {
        $this->colors16 = self::validateAndCopy($colors16, 16, '16-color');
        $this->colors256 = self::validateAndCopy($colors256, 256, '256-color');
        $this->colors16Oklab = ColorConvert::paletteToOklab($this->colors16);
        $this->colors256Oklab = ColorConvert::paletteToOklab($this->colors256);
    }

    public static function standard(): self
    {
        return self::$standard ??= new self(
            ColorConvert::standardAnsi16Palette(),
            ColorConvert::standardXterm256Palette(),
        );
    }

    /** @param array<int, array<int, int>> $colors16 @param array<int, array<int, int>> $colors256 */
    public static function of(array $colors16, array $colors256): self
    {
        return new self($colors16, $colors256);
    }

    /** @param array<int, array<int, int>> $colors16 */
    public static function ansi16(array $colors16): self
    {
        return new self($colors16, ColorConvert::standardXterm256Palette());
    }

    /** @param array<int, array<int, int>> $colors256 */
    public static function colors256(array $colors256): self
    {
        return new self(ColorConvert::standardAnsi16Palette(), $colors256);
    }

    public function nearest16(int $red, int $green, int $blue): int
    {
        return ColorConvert::nearestPaletteIndex($red, $green, $blue, $this->colors16Oklab);
    }

    public function nearest256(int $red, int $green, int $blue): int
    {
        return ColorConvert::nearestPaletteIndex($red, $green, $blue, $this->colors256Oklab);
    }

    /** @param array<int, array<int, int>> $source @return list<array{0: int, 1: int, 2: int}> */
    private static function validateAndCopy(array $source, int $expectedSize, string $label): array
    {
        if (count($source) !== $expectedSize) {
            throw new \InvalidArgumentException(sprintf(
                '%s palette must contain exactly %d colors',
                $label,
                $expectedSize,
            ));
        }
        $copy = [];
        foreach (array_values($source) as $index => $rgb) {
            if (!is_array($rgb) || count($rgb) !== 3) {
                throw new \InvalidArgumentException(sprintf(
                    '%s color %d must contain exactly 3 RGB channels',
                    $label,
                    $index,
                ));
            }
            $channels = array_values($rgb);
            foreach ($channels as $channel) {
                if (!is_int($channel)) {
                    throw new \TypeError('Palette RGB channels must be integers');
                }
                if ($channel < 0 || $channel > 255) {
                    throw new \InvalidArgumentException('Palette RGB channels must be in [0, 255]');
                }
            }
            $copy[] = [$channels[0], $channels[1], $channels[2]];
        }
        return $copy;
    }
}
