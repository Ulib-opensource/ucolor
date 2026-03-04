package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class HslTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    private void assertRgbClose(int[] expected, int[] actual, int tolerance) {
        for (int i = 0; i < 3; i++) {
            assertTrue(Math.abs(expected[i] - actual[i]) <= tolerance,
                "Component " + i + ": expected " + expected[i] + " ± " + tolerance + " got " + actual[i]);
        }
    }

    @Test
    void hslRed() {
        assertRgbClose(new int[]{255, 0, 0}, UColor.hsl(0, 100, 50).toRgb(), 1);
    }

    @Test
    void hslGreen() {
        assertRgbClose(new int[]{0, 255, 0}, UColor.hsl(120, 100, 50).toRgb(), 1);
    }

    @Test
    void hslBlue() {
        assertRgbClose(new int[]{0, 0, 255}, UColor.hsl(240, 100, 50).toRgb(), 1);
    }

    @Test
    void hslWhite() {
        assertArrayEquals(new int[]{255, 255, 255}, UColor.hsl(0, 0, 100).toRgb());
    }

    @Test
    void hslBlack() {
        assertArrayEquals(new int[]{0, 0, 0}, UColor.hsl(0, 0, 0).toRgb());
    }

    @Test
    void hslGray() {
        assertRgbClose(new int[]{128, 128, 128}, UColor.hsl(0, 0, 50).toRgb(), 1);
    }

    @Test
    void hsl360SameAs0() {
        assertArrayEquals(UColor.hsl(0, 100, 50).toRgb(), UColor.hsl(360, 100, 50).toRgb());
    }

    @Test
    void hslNegativeWraps() {
        assertArrayEquals(UColor.hsl(330, 100, 50).toRgb(), UColor.hsl(-30, 100, 50).toRgb());
    }

    @Test
    void rgbToHslRed() {
        double[] hsl = UColor.rgb(255, 0, 0).toHsl();
        assertEquals(0, hsl[0], 0.5);
        assertEquals(100, hsl[1], 0.5);
        assertEquals(50, hsl[2], 0.5);
    }

    @Test
    void rgbToHslBlack() {
        double[] hsl = UColor.rgb(0, 0, 0).toHsl();
        assertEquals(0, hsl[0], 0.1);
        assertEquals(0, hsl[1], 0.1);
        assertEquals(0, hsl[2], 0.1);
    }

    @Test
    void rgbToHslWhite() {
        double[] hsl = UColor.rgb(255, 255, 255).toHsl();
        assertEquals(0, hsl[0], 0.1);
        assertEquals(0, hsl[1], 0.1);
        assertEquals(100, hsl[2], 0.1);
    }
}
