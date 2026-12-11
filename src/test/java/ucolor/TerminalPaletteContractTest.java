package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/** Palette construction, custom quantization, terminal-mode detection and ANSI output contracts. */
class TerminalPaletteContractTest {

    @BeforeEach
    void resetTerminalGlobals() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
        UColor.resetTerminalPalette();
    }

    @AfterEach
    void restoreTerminalGlobals() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
        UColor.resetTerminalPalette();
    }

    @Test
    void modeDetectionHonorsNoColorForceLevelsAndTerminalCapabilities() {
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of()));
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("TERM", "xterm-256color")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(true, Map.of()));
        assertEquals(ColorMode.NONE, UColor.detectMode(true, Map.of("TERM", "dumb")));
        assertEquals(ColorMode.NONE, UColor.detectMode(true,
            Map.of("TERM", "dumb", "COLORTERM", "truecolor")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(true,
            Map.of("TERM", "xterm", "COLORTERM", "TrUeCoLoR")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(true,
            Map.of("COLORTERM", "24BIT")));
        assertEquals(ColorMode.COLORS_256, UColor.detectMode(true,
            Map.of("TERM", "XTERM-256COLOR")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(true,
            Map.of("TERM", "vt100")));

        assertEquals(ColorMode.NONE, UColor.detectMode(true, Map.of("NO_COLOR", "1", "FORCE_COLOR", "3")));
        assertEquals(ColorMode.NONE, UColor.detectMode(true, Map.of("NO_COLOR", " ", "FORCE_COLOR", "3")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(true, Map.of("NO_COLOR", "", "FORCE_COLOR", "1")));
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("FORCE_COLOR", "0")));
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("FORCE_COLOR", "false")));
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("FORCE_COLOR", "OFF")));
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("FORCE_COLOR", "never")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(false, Map.of("FORCE_COLOR", " 1 ")));
        assertEquals(ColorMode.COLORS_256, UColor.detectMode(false, Map.of("FORCE_COLOR", "2")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(false, Map.of("FORCE_COLOR", "3")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(false, Map.of("FORCE_COLOR", "unexpected")));

        Map<String, String> nullForceColor = new HashMap<>();
        nullForceColor.put("FORCE_COLOR", null);
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(false, nullForceColor));
        assertThrows(NullPointerException.class, () -> UColor.detectMode(true, null));
    }

    @Test
    void forcedModesReportCapabilitiesAndRenderTruecolorSequencesExactly() {
        UColor color = UColor.rgb(12, 34, 56);
        UColor.forceMode(ColorMode.TRUE_COLOR);
        assertTrue(UColor.isSupported());
        assertTrue(UColor.is24BitSupported());
        assertEquals("\u001B[38;2;12;34;56m", color.fg());
        assertEquals("\u001B[48;2;12;34;56m", color.bg());
        assertEquals("\u001B[38;2;12;34;56mX\u001B[0m", color.wrap("X"));
        assertEquals("\u001B[48;2;12;34;56mX\u001B[0m", color.wrapBg("X"));

        UColor.forceMode(ColorMode.COLORS_16);
        assertTrue(UColor.isSupported());
        assertFalse(UColor.is24BitSupported());
        UColor.forceMode(ColorMode.COLORS_256);
        assertTrue(UColor.isSupported());
        assertFalse(UColor.is24BitSupported());
        UColor.forceMode(ColorMode.NONE);
        assertFalse(UColor.isSupported());
        assertFalse(UColor.is24BitSupported());
        assertEquals("", color.fg());
        assertEquals("", color.bg());
        assertEquals("X", color.wrap("X"));
        assertEquals("X", color.wrapBg("X"));
        assertThrows(NullPointerException.class, () -> UColor.forceMode(null));
    }

    @Test
    void translucentColorsRequireCompositingInEveryColorEmittingModeOnly() {
        UColor translucent = UColor.rgba(20, 30, 40, 254);
        for (ColorMode mode : new ColorMode[] {
            ColorMode.TRUE_COLOR, ColorMode.COLORS_256, ColorMode.COLORS_16
        }) {
            UColor.forceMode(mode);
            assertThrows(IllegalStateException.class, translucent::fg);
            assertThrows(IllegalStateException.class, translucent::bg);
            assertThrows(IllegalStateException.class, () -> translucent.wrap("text"));
            assertThrows(IllegalStateException.class, () -> translucent.wrapBg("text"));
        }
        UColor.forceMode(ColorMode.NONE);
        assertEquals("", translucent.fg());
        assertEquals("", translucent.bg());
        assertEquals("text", translucent.wrap("text"));
        assertEquals("text", translucent.wrapBg("text"));
    }

    @Test
    void allSixteenCustomAnsiEntriesMapToTheCorrectForegroundAndBackgroundCodes() {
        int[][] colors = uniqueAnsi16();
        UColor.setTerminalPalette(TerminalPalette.ansi16(colors));
        UColor.forceMode(ColorMode.COLORS_16);
        for (int index = 0; index < 16; index++) {
            UColor color = UColor.rgb(colors[index][0], colors[index][1], colors[index][2]);
            int offset = index < 8 ? index : index - 8;
            String foreground = index < 8 ? "\u001B[" + (30 + offset) + "m" : "\u001B[" + (90 + offset) + "m";
            String background = index < 8 ? "\u001B[" + (40 + offset) + "m" : "\u001B[" + (100 + offset) + "m";
            assertEquals(foreground, color.fg(), "ANSI 16 foreground index " + index);
            assertEquals(background, color.bg(), "ANSI 16 background index " + index);
        }
    }

    @Test
    void all256CustomEntriesMapToTheirExactForegroundAndBackgroundIndexes() {
        int[][] colors = unique256();
        UColor.setTerminalPalette(TerminalPalette.colors256(colors));
        UColor.forceMode(ColorMode.COLORS_256);
        for (int index = 0; index < 256; index++) {
            UColor color = UColor.rgb(colors[index][0], colors[index][1], colors[index][2]);
            assertEquals("\u001B[38;5;" + index + "m", color.fg(), "ANSI 256 foreground index " + index);
            assertEquals("\u001B[48;5;" + index + "m", color.bg(), "ANSI 256 background index " + index);
        }
    }

    @Test
    void palettesCopyCallerArraysAndRejectInvalidTables() {
        int[][] colors16 = uniqueAnsi16();
        int[][] colors256 = unique256();
        int[] first16 = colors16[4].clone();
        int[] exact256 = colors256[42].clone();
        TerminalPalette palette = TerminalPalette.of(colors16, colors256);
        colors16[4][0] = 255;
        colors16[4] = null;
        colors256[42][2] = 0;
        colors256[43] = null;

        UColor.setTerminalPalette(palette);
        UColor.forceMode(ColorMode.COLORS_16);
        assertEquals("\u001B[34m", UColor.rgb(first16[0], first16[1], first16[2]).fg());
        UColor.forceMode(ColorMode.COLORS_256);
        assertEquals("\u001B[38;5;42m", UColor.rgb(exact256[0], exact256[1], exact256[2]).fg());
        assertNotNull(UColor.getTerminalPalette());
        assertThrows(NullPointerException.class, () -> UColor.setTerminalPalette(null));

        assertThrows(NullPointerException.class, () -> TerminalPalette.of(null, unique256()));
        assertThrows(NullPointerException.class, () -> TerminalPalette.of(uniqueAnsi16(), null));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.ansi16(new int[15][3]));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.colors256(new int[255][3]));
        assertThrows(NullPointerException.class, () -> TerminalPalette.ansi16(rowsWithNull(16, 3, 2)));
        assertThrows(NullPointerException.class, () -> TerminalPalette.colors256(rowsWithNull(256, 3, 10)));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.ansi16(rowsWithWrongWidth(16, 2, 0)));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.colors256(rowsWithWrongWidth(256, 4, 0)));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.ansi16(rowsWithInvalidChannel(16, -1)));
        assertThrows(IllegalArgumentException.class, () -> TerminalPalette.colors256(rowsWithInvalidChannel(256, 256)));
    }

    @Test
    void duplicatePaletteEntriesResolveDeterministicallyToTheFirstIndex() {
        UColor.setTerminalPalette(TerminalPalette.of(new int[16][3], new int[256][3]));
        UColor.forceMode(ColorMode.COLORS_16);
        assertEquals("\u001B[30m", UColor.rgb(0, 0, 0).fg());
        UColor.forceMode(ColorMode.COLORS_256);
        assertEquals("\u001B[38;5;0m", UColor.rgb(0, 0, 0).fg());
    }

    @Test
    void standardXtermPaletteHasTheExpectedCubeAndGrayscaleRamp() {
        int[][] palette = ColorConvert.standardXterm256Palette();
        assertEquals(256, palette.length);
        assertArrayEquals(new int[] {0, 0, 0}, palette[16]);
        assertArrayEquals(new int[] {0, 0, 255}, palette[21]);
        assertArrayEquals(new int[] {255, 0, 0}, palette[196]);
        assertArrayEquals(new int[] {255, 255, 255}, palette[231]);
        assertArrayEquals(new int[] {8, 8, 8}, palette[232]);
        assertArrayEquals(new int[] {238, 238, 238}, palette[255]);
        assertEquals(244, ColorConvert.rgbTo256(128, 128, 128));
        palette[196][0] = 0;
        assertArrayEquals(new int[] {255, 0, 0}, ColorConvert.standardXterm256Palette()[196]);
    }

    private static int[][] uniqueAnsi16() {
        int[][] colors = new int[16][3];
        for (int i = 0; i < colors.length; i++) {
            colors[i] = new int[] {i * 17, (15 - i) * 17, (i * 37) & 255};
        }
        return colors;
    }

    private static int[][] unique256() {
        int[][] colors = new int[256][3];
        for (int i = 0; i < colors.length; i++) colors[i] = new int[] {0, 1, i};
        return colors;
    }

    private static int[][] rowsWithNull(int size, int width, int nullAt) {
        int[][] values = new int[size][width];
        values[nullAt] = null;
        return values;
    }

    private static int[][] rowsWithWrongWidth(int size, int width, int wrongAt) {
        int[][] values = new int[size][3];
        values[wrongAt] = new int[width];
        return values;
    }

    private static int[][] rowsWithInvalidChannel(int size, int value) {
        int[][] values = new int[size][3];
        values[0][1] = value;
        return values;
    }
}
