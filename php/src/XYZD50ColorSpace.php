<?php

declare(strict_types=1);

namespace UColor;

/** Identity adapter for CIE XYZ D50. */
final class XYZD50ColorSpace extends AbstractColorSpace
{
    public function __construct()
    {
        parent::__construct(3, 'XYZ D50');
    }

    public function toXyzD50(array $components): array
    {
        $this->requireComponents($components);
        return array_map(static fn (int|float $value): float => (float) $value, $components);
    }

    public function fromXyzD50(array $xyz): array
    {
        if (count($xyz) !== 3) {
            throw new \InvalidArgumentException('XYZ D50 must contain exactly three coordinates');
        }
        foreach ($xyz as $index => $value) {
            if ((!is_float($value) && !is_int($value)) || !is_finite((float) $value)) {
                throw new \InvalidArgumentException(sprintf('XYZ D50 coordinate %d must be finite', $index));
            }
        }
        return array_map(static fn (int|float $value): float => (float) $value, $xyz);
    }
}
