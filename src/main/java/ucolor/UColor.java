package ucolor;

import java.io.PrintStream;
import java.util.regex.Pattern;

public final class UColor {

    private static final String ESC = "\033[";
    private static final String RESET_SEQ = ESC + "0m";
    private static final Pattern ANSI_PATTERN = Pattern.compile("\033\\[[0-9;]*m");

    private static volatile ColorMode currentMode = ColorMode.AUTO;

    private final int r;
    private final int g;
    private final int b;
    private final String fgSeq;
    private final String bgSeq;

    // ── Constructor ──

    private UColor(int r, int g, int b) {
        this.r = r;
        this.g = g;
        this.b = b;
        this.fgSeq = buildFg(r, g, b);
        this.bgSeq = buildBg(r, g, b);
    }

    // ── Factory methods ──

    public static UColor rgb(int r, int g, int b) {
        return new UColor(
            ColorConvert.clamp(r, 0, 255),
            ColorConvert.clamp(g, 0, 255),
            ColorConvert.clamp(b, 0, 255)
        );
    }

    public static UColor hex(String hex) {
        String h = hex.startsWith("#") ? hex.substring(1) : hex;
        int len = h.length();
        if (len == 3) {
            h = "" + h.charAt(0) + h.charAt(0)
                    + h.charAt(1) + h.charAt(1)
                    + h.charAt(2) + h.charAt(2);
        } else if (len != 6) {
            throw new IllegalArgumentException("Invalid hex length: " + len);
        }
        try {
            int r = Integer.parseInt(h.substring(0, 2), 16);
            int g = Integer.parseInt(h.substring(2, 4), 16);
            int b = Integer.parseInt(h.substring(4, 6), 16);
            return new UColor(r, g, b);
        } catch (NumberFormatException e) {
            throw new IllegalArgumentException("Invalid hex color: " + hex);
        }
    }

    public static UColor hsl(double h, double s, double l) {
        int[] rgb = ColorConvert.hslToRgb(h, s, l);
        return new UColor(rgb[0], rgb[1], rgb[2]);
    }

    public static UColor oklch(double L, double C, double h) {
        int[] rgb = ColorConvert.oklchToRgb(L, C, h);
        return new UColor(rgb[0], rgb[1], rgb[2]);
    }

    public static UColor css(String name) {
        int[] rgb = CssColors.get(name);
        return new UColor(rgb[0], rgb[1], rgb[2]);
    }

    // ── Conversion ──

    public int[] toRgb() {
        return new int[] { r, g, b };
    }

    public String toHex() {
        return String.format("#%02X%02X%02X", r, g, b);
    }

    public double[] toHsl() {
        return ColorConvert.rgbToHsl(r, g, b);
    }

    public double[] toOklch() {
        return ColorConvert.rgbToOklch(r, g, b);
    }

    // ── ANSI sequences ──

    public String fg() {
        ColorMode mode = effectiveMode();
        switch (mode) {
            case NONE: return "";
            case COLORS_16: return ESC + (30 + ColorConvert.rgbTo16(r, g, b)) + "m";
            case COLORS_256: return ESC + "38;5;" + ColorConvert.rgbTo256(r, g, b) + "m";
            default: return fgSeq;
        }
    }

    public String bg() {
        ColorMode mode = effectiveMode();
        switch (mode) {
            case NONE: return "";
            case COLORS_16: return ESC + (40 + ColorConvert.rgbTo16(r, g, b)) + "m";
            case COLORS_256: return ESC + "48;5;" + ColorConvert.rgbTo256(r, g, b) + "m";
            default: return bgSeq;
        }
    }

    public String wrap(String text) {
        if (effectiveMode() == ColorMode.NONE) return text;
        return fg() + text + RESET_SEQ;
    }

    public String wrapBg(String text) {
        if (effectiveMode() == ColorMode.NONE) return text;
        return bg() + text + RESET_SEQ;
    }

    // ── Styles ──

    public StyledColor bold() { return new StyledColor(this, null).bold(); }
    public StyledColor dim() { return new StyledColor(this, null).dim(); }
    public StyledColor italic() { return new StyledColor(this, null).italic(); }
    public StyledColor underline() { return new StyledColor(this, null).underline(); }
    public StyledColor blink() { return new StyledColor(this, null).blink(); }
    public StyledColor reverse() { return new StyledColor(this, null).reverse(); }
    public StyledColor strikethrough() { return new StyledColor(this, null).strikethrough(); }

    public StyledColor on(UColor bg) {
        return new StyledColor(this, bg);
    }

    // ── Print ──

    public void print(String text) {
        System.out.print(wrap(text));
    }

    public void println(String text) {
        System.out.println(wrap(text));
    }

    public void printf(String fmt, Object... args) {
        String text = String.format(fmt, args);
        System.out.print(wrap(text));
    }

    public void printTo(PrintStream out, String text) {
        out.print(wrap(text));
    }

    // ── Static utilities ──

    public static String reset() {
        return RESET_SEQ;
    }

    public static String strip(String text) {
        if (text == null) return null;
        return ANSI_PATTERN.matcher(text).replaceAll("");
    }

    public static void forceMode(ColorMode mode) {
        currentMode = mode;
    }

    public static boolean isSupported() {
        String noColor = System.getenv("NO_COLOR");
        if (noColor != null) return false;
        if (System.console() == null) return false;
        String term = System.getenv("TERM");
        if ("dumb".equals(term)) return false;
        return true;
    }

    public static boolean is24BitSupported() {
        if (!isSupported()) return false;
        String ct = System.getenv("COLORTERM");
        return "truecolor".equals(ct) || "24bit".equals(ct);
    }

    // ── Internal ──

    static ColorMode effectiveMode() {
        ColorMode mode = currentMode;
        if (mode != ColorMode.AUTO) return mode;
        return detectMode();
    }

    private static ColorMode detectMode() {
        String noColor = System.getenv("NO_COLOR");
        if (noColor != null) return ColorMode.NONE;
        if (System.console() == null) return ColorMode.NONE;
        String term = System.getenv("TERM");
        if ("dumb".equals(term)) return ColorMode.NONE;
        String ct = System.getenv("COLORTERM");
        if ("truecolor".equals(ct) || "24bit".equals(ct)) return ColorMode.TRUE_COLOR;
        if (term != null && term.contains("256color")) return ColorMode.COLORS_256;
        // Default to truecolor for modern terminals
        return ColorMode.TRUE_COLOR;
    }

    private static String buildFg(int r, int g, int b) {
        return ESC + "38;2;" + r + ";" + g + ";" + b + "m";
    }

    private static String buildBg(int r, int g, int b) {
        return ESC + "48;2;" + r + ";" + g + ";" + b + "m";
    }

    int getR() { return r; }
    int getG() { return g; }
    int getB() { return b; }

    @Override
    public String toString() {
        return "UColor(r=" + r + ", g=" + g + ", b=" + b + ")";
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof UColor)) return false;
        UColor c = (UColor) o;
        return r == c.r && g == c.g && b == c.b;
    }

    @Override
    public int hashCode() {
        return 31 * (31 * r + g) + b;
    }
}
