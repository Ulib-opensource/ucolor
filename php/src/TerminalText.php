<?php

declare(strict_types=1);

namespace UColor;

/** ANSI/ECMA-48 sanitizing and terminal-cell-width helpers. */
final class TerminalText
{
    private function __construct()
    {
    }

    public static function strip(?string $text): ?string
    {
        if ($text === null) {
            return null;
        }
        $characters = self::characters($text);
        $plain = [];
        $length = count($characters);
        for ($index = 0; $index < $length;) {
            $current = self::codepoint($characters[$index]);
            if ($current === 0x1B) {
                if ($index + 1 >= $length) {
                    break;
                }
                $introducer = $characters[$index + 1];
                if ($introducer === '[') {
                    $index = self::skipCsi($characters, $index + 2);
                } elseif ($introducer === ']') {
                    $index = self::skipOsc($characters, $index + 2);
                } elseif (in_array($introducer, ['P', 'X', '^', '_'], true)) {
                    $index = self::skipStringControl($characters, $index + 2);
                } else {
                    $index = self::skipEscapeSequence($characters, $index);
                }
                continue;
            }
            if ($current === 0x9B) {
                $index = self::skipCsi($characters, $index + 1);
                continue;
            }
            if ($current === 0x9D) {
                $index = self::skipOsc($characters, $index + 1);
                continue;
            }
            if (in_array($current, [0x90, 0x9E, 0x9F], true)) {
                $index = self::skipStringControl($characters, $index + 1);
                continue;
            }
            if (
                $current === 0x9C
                || $current === 0x7F
                || ($current < 0x20 && !in_array($current, [0x0A, 0x0D, 0x09], true))
                || ($current >= 0x80 && $current <= 0x9F)
            ) {
                $index++;
                continue;
            }
            $plain[] = $characters[$index++];
        }
        return implode('', $plain);
    }

    /** @param list<string> $characters */
    private static function skipCsi(array $characters, int $offset): int
    {
        $length = count($characters);
        for ($index = $offset; $index < $length;) {
            $current = self::codepoint($characters[$index++]);
            if ($current >= 0x40 && $current <= 0x7E) {
                return $index;
            }
            if ($current === 0x1B || $current === 0x9B) {
                return $index - 1;
            }
        }
        return $length;
    }

    /** @param list<string> $characters */
    private static function skipOsc(array $characters, int $offset): int
    {
        $length = count($characters);
        for ($index = $offset; $index < $length;) {
            $current = self::codepoint($characters[$index++]);
            if ($current === 0x07 || $current === 0x9C) {
                return $index;
            }
            if ($current === 0x1B && $index < $length && $characters[$index] === '\\') {
                return $index + 1;
            }
        }
        return $length;
    }

    /** @param list<string> $characters */
    private static function skipStringControl(array $characters, int $offset): int
    {
        $length = count($characters);
        for ($index = $offset; $index < $length;) {
            $current = self::codepoint($characters[$index++]);
            if ($current === 0x9C) {
                return $index;
            }
            if ($current === 0x1B && $index < $length && $characters[$index] === '\\') {
                return $index + 1;
            }
        }
        return $length;
    }

    /** @param list<string> $characters */
    private static function skipEscapeSequence(array $characters, int $escapeOffset): int
    {
        $index = $escapeOffset + 1;
        $length = count($characters);
        if ($index >= $length) {
            return $index;
        }
        $current = self::codepoint($characters[$index++]);
        if ($current >= 0x20 && $current <= 0x2F) {
            while ($index < $length) {
                $next = self::codepoint($characters[$index]);
                if ($next < 0x20 || $next > 0x2F) {
                    break;
                }
                $index++;
            }
            if ($index < $length) {
                $next = self::codepoint($characters[$index]);
                if ($next >= 0x30 && $next <= 0x7E) {
                    return $index + 1;
                }
            }
        }
        return $index;
    }

    public static function visibleLength(string $text): int
    {
        $plain = self::strip($text);
        $characters = self::characters($plain ?? '');
        $column = 0;
        $maximum = 0;
        $lastClusterWidth = 0;
        $joinNext = false;
        $regionalPending = false;
        foreach ($characters as $character) {
            $codepoint = self::codepoint($character);
            if ($codepoint === 0x0A || $codepoint === 0x0D) {
                $maximum = max($maximum, $column);
                $column = 0;
                $lastClusterWidth = 0;
                $joinNext = false;
                $regionalPending = false;
                continue;
            }
            if ($codepoint === 0x09) {
                $tabWidth = 8 - ($column % 8);
                $column += $tabWidth;
                $lastClusterWidth = $tabWidth;
                $joinNext = false;
                $regionalPending = false;
                continue;
            }
            if ($codepoint === 0x200D) {
                $joinNext = true;
                continue;
            }
            if ($codepoint === 0xFE0F) {
                if ($lastClusterWidth === 1) {
                    $column++;
                    $lastClusterWidth = 2;
                }
                continue;
            }
            if (self::isZeroWidth($codepoint, $character)) {
                continue;
            }
            if (self::isRegionalIndicator($codepoint)) {
                if (!$regionalPending) {
                    $column += 2;
                }
                $regionalPending = !$regionalPending;
                $lastClusterWidth = 2;
                $joinNext = false;
                continue;
            }
            $regionalPending = false;
            $width = self::isWide($codepoint) ? 2 : 1;
            if ($joinNext) {
                if ($width > $lastClusterWidth) {
                    $column += $width - $lastClusterWidth;
                }
                $lastClusterWidth = max($lastClusterWidth, $width);
                $joinNext = false;
            } else {
                $column += $width;
                $lastClusterWidth = $width;
            }
        }
        return max($maximum, $column);
    }

    public static function escapeControls(string $text): string
    {
        $safe = [];
        foreach (self::characters($text) as $character) {
            $codepoint = self::codepoint($character);
            if ($codepoint === 0x0A || $codepoint === 0x09) {
                $safe[] = $character;
            } elseif ($codepoint >= 0 && $codepoint <= 0x1F) {
                $safe[] = self::fromCodepoint(0x2400 + $codepoint);
            } elseif ($codepoint === 0x7F) {
                $safe[] = "\u{2421}";
            } elseif ($codepoint >= 0x80 && $codepoint <= 0x9F) {
                $safe[] = "\u{FFFD}";
            } else {
                $safe[] = $character;
            }
        }
        return implode('', $safe);
    }

    public static function link(string $text, string $url, bool $enabled = true): string
    {
        foreach (self::characters($url) as $character) {
            $codepoint = self::codepoint($character);
            if ($codepoint < 0x20 || ($codepoint >= 0x7F && $codepoint <= 0x9F)) {
                throw new \InvalidArgumentException('Hyperlink URL must not contain control characters');
            }
        }
        $safeText = self::escapeControls($text);
        if (!$enabled) {
            return $safeText;
        }
        return "\033]8;;" . $url . "\033\\" . $safeText . "\033]8;;\033\\";
    }

    /** @return list<string> */
    private static function characters(string $text): array
    {
        if ($text === '') {
            return [];
        }
        $characters = preg_split('//u', $text, -1, PREG_SPLIT_NO_EMPTY);
        if ($characters === false) {
            throw new \InvalidArgumentException('Text must be valid UTF-8');
        }
        return array_values($characters);
    }

    private static function codepoint(string $character): int
    {
        $bytes = array_values(unpack('C*', $character) ?: []);
        $first = $bytes[0] ?? 0;
        if ($first < 0x80) {
            return $first;
        }
        if (($first & 0xE0) === 0xC0 && count($bytes) >= 2) {
            return (($first & 0x1F) << 6) | ($bytes[1] & 0x3F);
        }
        if (($first & 0xF0) === 0xE0 && count($bytes) >= 3) {
            return (($first & 0x0F) << 12) | (($bytes[1] & 0x3F) << 6) | ($bytes[2] & 0x3F);
        }
        if (($first & 0xF8) === 0xF0 && count($bytes) >= 4) {
            return (($first & 0x07) << 18) | (($bytes[1] & 0x3F) << 12) | (($bytes[2] & 0x3F) << 6) | ($bytes[3] & 0x3F);
        }
        throw new \InvalidArgumentException('Text must be valid UTF-8');
    }

    private static function fromCodepoint(int $codepoint): string
    {
        if ($codepoint <= 0x7F) {
            return chr($codepoint);
        }
        if ($codepoint <= 0x7FF) {
            return chr(0xC0 | ($codepoint >> 6))
                . chr(0x80 | ($codepoint & 0x3F));
        }
        if ($codepoint <= 0xFFFF) {
            return chr(0xE0 | ($codepoint >> 12))
                . chr(0x80 | (($codepoint >> 6) & 0x3F))
                . chr(0x80 | ($codepoint & 0x3F));
        }
        return chr(0xF0 | ($codepoint >> 18))
            . chr(0x80 | (($codepoint >> 12) & 0x3F))
            . chr(0x80 | (($codepoint >> 6) & 0x3F))
            . chr(0x80 | ($codepoint & 0x3F));
    }

    private static function isZeroWidth(int $codepoint, string $character): bool
    {
        if (
            ($codepoint >= 0xFE00 && $codepoint <= 0xFE0F)
            || ($codepoint >= 0xE0100 && $codepoint <= 0xE01EF)
            || ($codepoint >= 0x1F3FB && $codepoint <= 0x1F3FF)
        ) {
            return true;
        }
        return preg_match('/^[\p{Mn}\p{Mc}\p{Me}\p{Cf}]$/u', $character) === 1;
    }

    private static function isRegionalIndicator(int $codepoint): bool
    {
        return $codepoint >= 0x1F1E6 && $codepoint <= 0x1F1FF;
    }

    private static function isWide(int $codepoint): bool
    {
        return (
            ($codepoint >= 0x1100 && $codepoint <= 0x115F)
            || $codepoint === 0x2329 || $codepoint === 0x232A
            || ($codepoint >= 0x2E80 && $codepoint <= 0xA4CF)
            || ($codepoint >= 0xA960 && $codepoint <= 0xA97C)
            || ($codepoint >= 0xAC00 && $codepoint <= 0xD7A3)
            || ($codepoint >= 0xF900 && $codepoint <= 0xFAFF)
            || ($codepoint >= 0xFE10 && $codepoint <= 0xFE19)
            || ($codepoint >= 0xFE30 && $codepoint <= 0xFE6F)
            || ($codepoint >= 0xFF00 && $codepoint <= 0xFF60)
            || ($codepoint >= 0xFFE0 && $codepoint <= 0xFFE6)
            || ($codepoint >= 0x1F300 && $codepoint <= 0x1FAFF)
            || ($codepoint >= 0x20000 && $codepoint <= 0x3FFFD)
        );
    }
}
