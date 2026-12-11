<?php

declare(strict_types=1);

namespace UColor;

/** Linear-light Display-P3 adapter with XYZ D50 as its connection space. */
final class LinearDisplayP3ColorSpace extends AbstractColorSpace
{
    public function __construct()
    {
        parent::__construct(3, 'linear Display-P3');
    }

    public function toXyzD50(array $components): array
    {
        $this->requireComponents($components);
        $xyzD65 = ColorConvert::linearDisplayP3ToXyz((float) $components[0], (float) $components[1], (float) $components[2]);
        return ColorConvert::xyzD65ToD50(...$xyzD65);
    }

    public function fromXyzD50(array $xyz): array
    {
        if (count($xyz) !== 3) {
            throw new \InvalidArgumentException('XYZ D50 must contain exactly three coordinates');
        }
        $xyzD65 = ColorConvert::xyzD50ToD65((float) $xyz[0], (float) $xyz[1], (float) $xyz[2]);
        return ColorConvert::xyzD65ToLinearDisplayP3(...$xyzD65);
    }
}
