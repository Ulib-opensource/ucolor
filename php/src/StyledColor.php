<?php

declare(strict_types=1);

namespace UColor;

/** Immutable chain of text styles plus optional foreground/background colors. */
final class StyledColor implements \Stringable
{
    private const ESC = "\033[";
    private const RESET_SEQ = "\033[0m";

    /** @param list<int> $styles */
    public function __construct(
        private readonly UColor $foreground,
        private readonly ?UColor $background,
        private readonly array $styles = [],
    ) {
    }

    private function withStyle(int $code): self
    {
        if (in_array($code, $this->styles, true)) {
            return $this;
        }
        return new self($this->foreground, $this->background, [...$this->styles, $code]);
    }

    public function bold(): self { return $this->withStyle(1); }
    public function dim(): self { return $this->withStyle(2); }
    public function italic(): self { return $this->withStyle(3); }
    public function underline(): self { return $this->withStyle(4); }
    public function blink(): self { return $this->withStyle(5); }
    public function reverse(): self { return $this->withStyle(7); }
    public function strikethrough(): self { return $this->withStyle(9); }

    public function on(?UColor $background): self
    {
        return new self($this->foreground, $background, $this->styles);
    }

    public function fg(): string
    {
        return $this->buildPrefix();
    }

    public function bg(): string
    {
        return $this->background?->bg() ?? '';
    }

    public function wrap(string $text): string
    {
        if (UColor::effectiveMode() === ColorMode::NONE) {
            return $text;
        }
        return $this->buildPrefix() . $text . self::RESET_SEQ;
    }

    public function wrapBg(string $text): string
    {
        if (UColor::effectiveMode() === ColorMode::NONE) {
            return $text;
        }
        if ($this->background !== null) {
            return $this->buildPrefix() . $text . self::RESET_SEQ;
        }
        return $this->foreground->wrapBg($text);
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

    private function buildPrefix(): string
    {
        if (UColor::effectiveMode() === ColorMode::NONE) {
            return '';
        }
        $parts = [];
        foreach ($this->styles as $code) {
            $parts[] = self::ESC . $code . 'm';
        }
        $foreground = $this->foreground;
        if (!$foreground->isOpaque()) {
            if ($this->background === null || !$this->background->isOpaque()) {
                throw new \LogicException('A translucent foreground needs an explicit opaque background for terminal output');
            }
            $foreground = $foreground->compositeOn($this->background);
        }
        $parts[] = $foreground->fg();
        if ($this->background !== null) {
            $parts[] = $this->background->bg();
        }
        return implode('', $parts);
    }

    public function toString(): string
    {
        return sprintf(
            'StyledColor(fg=%s, bg=%s, styles=[%s])',
            $this->foreground->toString(),
            $this->background?->toString() ?? 'null',
            implode(', ', $this->styles),
        );
    }

    public function __toString(): string
    {
        return $this->toString();
    }
}
