<?php

declare(strict_types=1);

namespace UColor;

abstract class AbstractColorSpace implements ColorSpace
{
    public function __construct(
        private readonly int $components,
        private readonly string $spaceName,
    ) {
        if ($components < 1) {
            throw new \InvalidArgumentException('A color space must have at least one component');
        }
    }

    final public function numComponents(): int
    {
        return $this->components;
    }

    final public function name(): string
    {
        return $this->spaceName;
    }

    /** @param list<float|int> $components */
    final protected function requireComponents(array $components): void
    {
        if (count($components) !== $this->components) {
            throw new \InvalidArgumentException(sprintf(
                'Expected %d components for %s',
                $this->components,
                $this->spaceName,
            ));
        }
        foreach ($components as $index => $component) {
            if ((!is_float($component) && !is_int($component)) || !is_finite((float) $component)) {
                throw new \InvalidArgumentException(sprintf('Component %d for %s must be finite', $index, $this->spaceName));
            }
        }
    }
}
