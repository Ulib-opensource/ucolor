"""ANSI/ECMA-48 sanitizing and terminal cell-width helpers."""

from __future__ import annotations

import unicodedata


def strip(text: str | None) -> str | None:
    if text is None:
        return None
    plain: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        current = ord(text[index])
        if current == 0x1B:
            if index + 1 >= length:
                break
            introducer = text[index + 1]
            if introducer == "[":
                index = _skip_csi(text, index + 2)
            elif introducer == "]":
                index = _skip_osc(text, index + 2)
            elif introducer in ("P", "X", "^", "_"):
                index = _skip_string_control(text, index + 2)
            else:
                index = _skip_escape_sequence(text, index)
            continue
        if current == 0x9B:
            index = _skip_csi(text, index + 1)
            continue
        if current == 0x9D:
            index = _skip_osc(text, index + 1)
            continue
        if current in (0x90, 0x9E, 0x9F):
            index = _skip_string_control(text, index + 1)
            continue
        if (
            current == 0x9C
            or current == 0x7F
            or (current < 0x20 and current not in (0x0A, 0x0D, 0x09))
            or 0x80 <= current <= 0x9F
        ):
            index += 1
            continue
        plain.append(text[index])
        index += 1
    return "".join(plain)


def _skip_csi(text: str, offset: int) -> int:
    index = offset
    while index < len(text):
        current = ord(text[index])
        index += 1
        if 0x40 <= current <= 0x7E:
            return index
        if current in (0x1B, 0x9B):
            return index - 1
    return len(text)


def _skip_osc(text: str, offset: int) -> int:
    index = offset
    while index < len(text):
        current = ord(text[index])
        index += 1
        if current in (0x07, 0x9C):
            return index
        if current == 0x1B and index < len(text) and text[index] == "\\":
            return index + 1
    return len(text)


def _skip_string_control(text: str, offset: int) -> int:
    index = offset
    while index < len(text):
        current = ord(text[index])
        index += 1
        if current == 0x9C:
            return index
        if current == 0x1B and index < len(text) and text[index] == "\\":
            return index + 1
    return len(text)


def _skip_escape_sequence(text: str, escape_offset: int) -> int:
    index = escape_offset + 1
    if index >= len(text):
        return index
    current = ord(text[index])
    index += 1
    if 0x20 <= current <= 0x2F:
        while index < len(text) and 0x20 <= ord(text[index]) <= 0x2F:
            index += 1
        if index < len(text) and 0x30 <= ord(text[index]) <= 0x7E:
            return index + 1
    return index


def visible_length(text: str) -> int:
    if text is None:
        raise TypeError("text must not be None")
    plain = strip(text)
    assert plain is not None
    column = 0
    maximum = 0
    last_cluster_width = 0
    join_next = False
    regional_pending = False
    for character in plain:
        codepoint = ord(character)
        if codepoint in (0x0A, 0x0D):
            maximum = max(maximum, column)
            column = 0
            last_cluster_width = 0
            join_next = False
            regional_pending = False
            continue
        if codepoint == 0x09:
            tab_width = 8 - (column % 8)
            column += tab_width
            last_cluster_width = tab_width
            join_next = False
            regional_pending = False
            continue
        if codepoint == 0x200D:
            join_next = True
            continue
        if codepoint == 0xFE0F:
            if last_cluster_width == 1:
                column += 1
                last_cluster_width = 2
            continue
        if _is_zero_width(codepoint):
            continue
        if _is_regional_indicator(codepoint):
            if not regional_pending:
                column += 2
            regional_pending = not regional_pending
            last_cluster_width = 2
            join_next = False
            continue
        regional_pending = False
        width = 2 if _is_wide(codepoint) else 1
        if join_next:
            if width > last_cluster_width:
                column += width - last_cluster_width
            last_cluster_width = max(last_cluster_width, width)
            join_next = False
        else:
            column += width
            last_cluster_width = width
    return max(maximum, column)


def escape_controls(text: str) -> str:
    if text is None:
        raise TypeError("text must not be None")
    safe: list[str] = []
    for character in text:
        codepoint = ord(character)
        if codepoint in (0x0A, 0x09):
            safe.append(character)
        elif 0 <= codepoint <= 0x1F:
            safe.append(chr(0x2400 + codepoint))
        elif codepoint == 0x7F:
            safe.append("\u2421")
        elif 0x80 <= codepoint <= 0x9F:
            safe.append("\uFFFD")
        else:
            safe.append(character)
    return "".join(safe)


def link(text: str, url: str, enabled: bool = True) -> str:
    if text is None:
        raise TypeError("text must not be None")
    if url is None:
        raise TypeError("url must not be None")
    if any(ord(character) < 0x20 or 0x7F <= ord(character) <= 0x9F for character in url):
        raise ValueError("Hyperlink URL must not contain control characters")
    safe_text = escape_controls(text)
    if not enabled:
        return safe_text
    return f"\x1b]8;;{url}\x1b\\{safe_text}\x1b]8;;\x1b\\"


def _is_zero_width(codepoint: int) -> bool:
    category = unicodedata.category(chr(codepoint))
    return (
        category in ("Mn", "Mc", "Me", "Cf")
        or 0xFE00 <= codepoint <= 0xFE0F
        or 0xE0100 <= codepoint <= 0xE01EF
        or 0x1F3FB <= codepoint <= 0x1F3FF
    )


def _is_regional_indicator(codepoint: int) -> bool:
    return 0x1F1E6 <= codepoint <= 0x1F1FF


def _is_wide(codepoint: int) -> bool:
    return (
        0x1100 <= codepoint <= 0x115F
        or codepoint in (0x2329, 0x232A)
        or 0x2E80 <= codepoint <= 0xA4CF
        or 0xA960 <= codepoint <= 0xA97C
        or 0xAC00 <= codepoint <= 0xD7A3
        or 0xF900 <= codepoint <= 0xFAFF
        or 0xFE10 <= codepoint <= 0xFE19
        or 0xFE30 <= codepoint <= 0xFE6F
        or 0xFF00 <= codepoint <= 0xFF60
        or 0xFFE0 <= codepoint <= 0xFFE6
        or 0x1F300 <= codepoint <= 0x1FAFF
        or 0x20000 <= codepoint <= 0x3FFFD
    )
