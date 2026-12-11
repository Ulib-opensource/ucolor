package ucolor;

import java.util.Objects;

/** ANSI escape, hyperlink and terminal-cell-width helpers. */
final class TerminalText {

    private TerminalText() {}

    /** Removes complete and incomplete ANSI/ECMA-48 controls without leaving introducer bytes. */
    static String strip(String text) {
        if (text == null) return null;
        StringBuilder plain = new StringBuilder(text.length());
        for (int i = 0; i < text.length();) {
            char current = text.charAt(i);
            if (current == '\u001B') {
                if (i + 1 >= text.length()) break;
                char introducer = text.charAt(i + 1);
                if (introducer == '[') {
                    i = skipCsi(text, i + 2);
                } else if (introducer == ']') {
                    i = skipOsc(text, i + 2);
                } else if (introducer == 'P' || introducer == 'X' || introducer == '^' || introducer == '_') {
                    i = skipStringControl(text, i + 2);
                } else {
                    i = skipEscapeSequence(text, i);
                }
                continue;
            }
            if (current == '\u009B') {
                i = skipCsi(text, i + 1);
                continue;
            }
            if (current == '\u009D') {
                i = skipOsc(text, i + 1);
                continue;
            }
            if (current == '\u0090' || current == '\u009E' || current == '\u009F') {
                i = skipStringControl(text, i + 1);
                continue;
            }
            if (current == '\u009C' || current == '\u007F'
                    || current < 0x20 && current != '\n' && current != '\r' && current != '\t'
                    || current >= 0x80 && current <= 0x9F) {
                i++;
                continue;
            }
            plain.append(current);
            i++;
        }
        return plain.toString();
    }

    private static int skipCsi(String text, int offset) {
        int i = offset;
        while (i < text.length()) {
            char current = text.charAt(i++);
            if (current >= 0x40 && current <= 0x7E) return i;
            if (current == '\u001B' || current == '\u009B') return i - 1;
        }
        return text.length();
    }

    private static int skipOsc(String text, int offset) {
        int i = offset;
        while (i < text.length()) {
            char current = text.charAt(i++);
            if (current == '\u0007' || current == '\u009C') return i;
            if (current == '\u001B' && i < text.length() && text.charAt(i) == '\\') return i + 1;
        }
        return text.length();
    }

    private static int skipStringControl(String text, int offset) {
        int i = offset;
        while (i < text.length()) {
            char current = text.charAt(i++);
            if (current == '\u009C') return i;
            if (current == '\u001B' && i < text.length() && text.charAt(i) == '\\') return i + 1;
        }
        return text.length();
    }

    private static int skipEscapeSequence(String text, int escapeOffset) {
        int i = escapeOffset + 1;
        if (i >= text.length()) return i;
        char current = text.charAt(i++);
        if (current >= 0x20 && current <= 0x2F) {
            while (i < text.length() && text.charAt(i) >= 0x20 && text.charAt(i) <= 0x2F) i++;
            if (i < text.length() && text.charAt(i) >= 0x30 && text.charAt(i) <= 0x7E) return i + 1;
        }
        return i;
    }

    /**
     * Returns the maximum terminal-cell width of any line after stripping ANSI
     * controls. Combining marks and joined emoji are treated as part of a cluster.
     */
    static int visibleLength(String text) {
        String plain = strip(Objects.requireNonNull(text, "text"));
        int column = 0;
        int maximum = 0;
        int lastClusterWidth = 0;
        boolean joinNext = false;
        boolean regionalIndicatorPending = false;

        for (int offset = 0; offset < plain.length();) {
            int codePoint = plain.codePointAt(offset);
            offset += Character.charCount(codePoint);

            if (codePoint == '\n' || codePoint == '\r') {
                maximum = Math.max(maximum, column);
                column = 0;
                lastClusterWidth = 0;
                joinNext = false;
                regionalIndicatorPending = false;
                continue;
            }
            if (codePoint == '\t') {
                int tabWidth = 8 - (column % 8);
                column += tabWidth;
                lastClusterWidth = tabWidth;
                joinNext = false;
                regionalIndicatorPending = false;
                continue;
            }
            if (codePoint == 0x200D) {
                joinNext = true;
                continue;
            }
            if (codePoint == 0xFE0F) {
                if (lastClusterWidth == 1) {
                    column++;
                    lastClusterWidth = 2;
                }
                continue;
            }
            if (isZeroWidth(codePoint)) continue;

            if (isRegionalIndicator(codePoint)) {
                if (!regionalIndicatorPending) column += 2;
                regionalIndicatorPending = !regionalIndicatorPending;
                lastClusterWidth = 2;
                joinNext = false;
                continue;
            }
            regionalIndicatorPending = false;

            int width = isWide(codePoint) ? 2 : 1;
            if (joinNext) {
                if (width > lastClusterWidth) column += width - lastClusterWidth;
                lastClusterWidth = Math.max(lastClusterWidth, width);
                joinNext = false;
            } else {
                column += width;
                lastClusterWidth = width;
            }
        }
        return Math.max(maximum, column);
    }

    /** Replaces control characters so user-provided text cannot inject ANSI/OSC sequences. */
    static String escapeControls(String text) {
        Objects.requireNonNull(text, "text");
        StringBuilder safe = new StringBuilder(text.length());
        for (int offset = 0; offset < text.length();) {
            int codePoint = text.codePointAt(offset);
            offset += Character.charCount(codePoint);
            if (codePoint == '\n' || codePoint == '\t') {
                safe.appendCodePoint(codePoint);
            } else if (codePoint >= 0 && codePoint <= 0x1F) {
                safe.appendCodePoint(0x2400 + codePoint);
            } else if (codePoint == 0x7F) {
                safe.append('\u2421');
            } else if (codePoint >= 0x80 && codePoint <= 0x9F) {
                safe.append('\uFFFD');
            } else {
                safe.appendCodePoint(codePoint);
            }
        }
        return safe.toString();
    }

    static String link(String text, String url, boolean enabled) {
        Objects.requireNonNull(text, "text");
        Objects.requireNonNull(url, "url");
        rejectControlCharacters(url);
        String safeText = escapeControls(text);
        if (!enabled) return safeText;
        String start = "\u001B]8;;" + url + "\u001B\\";
        String end = "\u001B]8;;\u001B\\";
        return start + safeText + end;
    }

    private static void rejectControlCharacters(String value) {
        for (int offset = 0; offset < value.length();) {
            int codePoint = value.codePointAt(offset);
            offset += Character.charCount(codePoint);
            if (codePoint < 0x20 || (codePoint >= 0x7F && codePoint <= 0x9F)) {
                throw new IllegalArgumentException("Hyperlink URL must not contain control characters");
            }
        }
    }

    private static boolean isZeroWidth(int codePoint) {
        int type = Character.getType(codePoint);
        return type == Character.NON_SPACING_MARK
            || type == Character.COMBINING_SPACING_MARK
            || type == Character.ENCLOSING_MARK
            || type == Character.FORMAT
            || (codePoint >= 0xFE00 && codePoint <= 0xFE0F)
            || (codePoint >= 0xE0100 && codePoint <= 0xE01EF)
            || (codePoint >= 0x1F3FB && codePoint <= 0x1F3FF);
    }

    private static boolean isRegionalIndicator(int codePoint) {
        return codePoint >= 0x1F1E6 && codePoint <= 0x1F1FF;
    }

    private static boolean isWide(int codePoint) {
        return codePoint >= 0x1100 && codePoint <= 0x115F
            || codePoint == 0x2329 || codePoint == 0x232A
            || codePoint >= 0x2E80 && codePoint <= 0xA4CF
            || codePoint >= 0xA960 && codePoint <= 0xA97C
            || codePoint >= 0xAC00 && codePoint <= 0xD7A3
            || codePoint >= 0xF900 && codePoint <= 0xFAFF
            || codePoint >= 0xFE10 && codePoint <= 0xFE19
            || codePoint >= 0xFE30 && codePoint <= 0xFE6F
            || codePoint >= 0xFF00 && codePoint <= 0xFF60
            || codePoint >= 0xFFE0 && codePoint <= 0xFFE6
            || codePoint >= 0x1F300 && codePoint <= 0x1FAFF
            || codePoint >= 0x20000 && codePoint <= 0x3FFFD;
    }
}
