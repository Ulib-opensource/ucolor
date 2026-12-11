package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

class TerminalColorTest {

    @AfterEach
    void restoreMode() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void ansi16UsesValidBrightForegroundAndBackgroundCodes() {
        UColor.forceMode(ColorMode.COLORS_16);
        assertEquals("\033[91m", UColor.rgb(255, 0, 0).fg());
        assertEquals("\033[101m", UColor.rgb(255, 0, 0).bg());
        assertEquals("\033[97m", UColor.rgb(255, 255, 255).fg());
        assertEquals("\033[107m", UColor.rgb(255, 255, 255).bg());
        assertEquals("\033[30m", UColor.rgb(0, 0, 0).fg());
        assertEquals("\033[40m", UColor.rgb(0, 0, 0).bg());
    }

    @Test
    void ansi256MappingConsidersGrayscaleRamp() {
        UColor.forceMode(ColorMode.COLORS_256);
        assertEquals(244, ColorConvert.rgbTo256(128, 128, 128));
        assertEquals("\033[38;5;244m", UColor.rgb(128, 128, 128).fg());
        assertEquals("\033[48;5;244m", UColor.rgb(128, 128, 128).bg());
    }

    @Test
    void noColorTakesPrecedenceOverForceColor() {
        assertEquals(ColorMode.NONE, UColor.detectMode(true,
            Map.of("NO_COLOR", "1", "FORCE_COLOR", "3")));
    }

    @Test
    void forceColorWorksWithoutTtyAndMapsLevels() {
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("FORCE_COLOR", "0")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(false, Map.of("FORCE_COLOR", "1")));
        assertEquals(ColorMode.COLORS_256, UColor.detectMode(false, Map.of("FORCE_COLOR", "2")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(false, Map.of("FORCE_COLOR", "3")));
    }

    @Test
    void autoDetectionUsesDeclaredCapabilitiesWithoutGuessingTruecolor() {
        assertEquals(ColorMode.NONE, UColor.detectMode(false, Map.of("TERM", "xterm-256color")));
        assertEquals(ColorMode.NONE, UColor.detectMode(true,
            Map.of("TERM", "dumb", "COLORTERM", "truecolor")));
        assertEquals(ColorMode.TRUE_COLOR, UColor.detectMode(true,
            Map.of("TERM", "xterm-256color", "COLORTERM", "truecolor")));
        assertEquals(ColorMode.COLORS_256, UColor.detectMode(true,
            Map.of("TERM", "xterm-256color")));
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(true,
            Map.of("TERM", "xterm")));
    }

    @Test
    void emptyNoColorDoesNotDisableAndForceModeOverridesDetection() {
        assertEquals(ColorMode.COLORS_16, UColor.detectMode(true, Map.of("NO_COLOR", "")));
        UColor.forceMode(ColorMode.TRUE_COLOR);
        assertTrue(UColor.isSupported());
        assertTrue(UColor.is24BitSupported());
        UColor.forceMode(ColorMode.NONE);
        assertFalse(UColor.isSupported());
        assertFalse(UColor.is24BitSupported());
    }
}
