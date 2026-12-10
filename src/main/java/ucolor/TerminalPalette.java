package ucolor;

import java.util.Objects;

/**
 * Immutable terminal color palette. Supply RGB triples in ANSI order for the
 * 16-color palette and index order for the 256-color palette.
 */
public final class TerminalPalette {

    private static final TerminalPalette STANDARD = new TerminalPalette(
        ColorConvert.standardAnsi16Palette(), ColorConvert.standardXterm256Palette());

    private final int[][] colors16;
    private final int[][] colors256;
    private final double[][] colors16Oklab;
    private final double[][] colors256Oklab;

    private TerminalPalette(int[][] colors16, int[][] colors256) {
        this.colors16 = validateAndCopy(colors16, 16, "16-color");
        this.colors256 = validateAndCopy(colors256, 256, "256-color");
        this.colors16Oklab = ColorConvert.paletteToOklab(this.colors16);
        this.colors256Oklab = ColorConvert.paletteToOklab(this.colors256);
    }

    /** Returns UColor's standard xterm-compatible palette. */
    public static TerminalPalette standard() {
        return STANDARD;
    }

    /** Creates a palette with custom 16-color and 256-color RGB tables. */
    public static TerminalPalette of(int[][] colors16, int[][] colors256) {
        return new TerminalPalette(colors16, colors256);
    }

    /** Uses a custom ANSI 16-color table and the standard xterm 256-color table. */
    public static TerminalPalette ansi16(int[][] colors16) {
        return new TerminalPalette(colors16, ColorConvert.standardXterm256Palette());
    }

    /** Uses the standard ANSI 16-color table and a custom 256-color table. */
    public static TerminalPalette colors256(int[][] colors256) {
        return new TerminalPalette(ColorConvert.standardAnsi16Palette(), colors256);
    }

    int nearest16(int r, int g, int b) {
        return ColorConvert.nearestPaletteIndex(r, g, b, colors16Oklab);
    }

    int nearest256(int r, int g, int b) {
        return ColorConvert.nearestPaletteIndex(r, g, b, colors256Oklab);
    }

    private static int[][] validateAndCopy(int[][] source, int expectedSize, String label) {
        Objects.requireNonNull(source, label + " colors");
        if (source.length != expectedSize) {
            throw new IllegalArgumentException(label + " palette must contain exactly " + expectedSize + " colors");
        }
        int[][] copy = new int[expectedSize][3];
        for (int i = 0; i < expectedSize; i++) {
            int[] rgb = Objects.requireNonNull(source[i], label + " color " + i);
            if (rgb.length != 3) {
                throw new IllegalArgumentException(label + " color " + i + " must contain exactly 3 RGB channels");
            }
            for (int channel = 0; channel < 3; channel++) {
                if (rgb[channel] < 0 || rgb[channel] > 255) {
                    throw new IllegalArgumentException(label + " RGB channels must be in [0, 255]");
                }
                copy[i][channel] = rgb[channel];
            }
        }
        return copy;
    }
}
