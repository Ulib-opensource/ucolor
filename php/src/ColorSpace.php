<?php

declare(strict_types=1);

namespace UColor;

/**
 * Adapter for a color space whose connection space is CIE XYZ D50.
 * Implementations should return native component arrays without clipping.
 */
interface ColorSpace
{
    public function numComponents(): int;

    /** @param list<float|int> $components @return array{0: float, 1: float, 2: float} */
    public function toXyzD50(array $components): array;

    /** @param array{0: float, 1: float, 2: float} $xyz @return list<float> */
    public function fromXyzD50(array $xyz): array;

    public function name(): string;
}
