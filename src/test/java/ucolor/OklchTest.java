package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class OklchTest {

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
    void oklchBlack() {
        assertRgbClose(new int[]{0, 0, 0}, UColor.oklch(0, 0, 0).toRgb(), 1);
    }

    @Test
    void oklchWhite() {
        assertRgbClose(new int[]{255, 255, 255}, UColor.oklch(1, 0, 0).toRgb(), 1);
    }

    @Test
    void oklchGrayNoChroma() {
        int[] rgb = UColor.oklch(0.5, 0, 0).toRgb();
        // Chroma 0 means gray: all components should be equal
        assertTrue(Math.abs(rgb[0] - rgb[1]) <= 1);
        assertTrue(Math.abs(rgb[1] - rgb[2]) <= 1);
    }

    @Test
    void oklchRoundTrip() {
        int[] orig = {255, 100, 50};
        UColor c = UColor.rgb(orig[0], orig[1], orig[2]);
        double[] oklch = c.toOklch();
        UColor c2 = UColor.oklch(oklch[0], oklch[1], oklch[2]);
        assertRgbClose(orig, c2.toRgb(), 2);
    }

    @Test
    void oklchRoundTripGreen() {
        int[] orig = {0, 200, 100};
        UColor c = UColor.rgb(orig[0], orig[1], orig[2]);
        double[] oklch = c.toOklch();
        UColor c2 = UColor.oklch(oklch[0], oklch[1], oklch[2]);
        assertRgbClose(orig, c2.toRgb(), 2);
    }

    @Test
    void oklchRoundTripBlue() {
        int[] orig = {50, 50, 200};
        UColor c = UColor.rgb(orig[0], orig[1], orig[2]);
        double[] oklch = c.toOklch();
        UColor c2 = UColor.oklch(oklch[0], oklch[1], oklch[2]);
        assertRgbClose(orig, c2.toRgb(), 2);
    }

    @Test
    void rgbToOklchBlack() {
        double[] oklch = UColor.rgb(0, 0, 0).toOklch();
        assertEquals(0, oklch[0], 0.01);
        assertEquals(0, oklch[1], 0.01);
    }

    @Test
    void rgbToOklchWhite() {
        double[] oklch = UColor.rgb(255, 255, 255).toOklch();
        assertEquals(1, oklch[0], 0.01);
        assertEquals(0, oklch[1], 0.01);
    }

    @Test
    void oklchHueCyclic() {
        // h=500 should wrap to h=140
        int[] rgb1 = UColor.oklch(0.5, 0.15, 140).toRgb();
        int[] rgb2 = UColor.oklch(0.5, 0.15, 500).toRgb();
        assertArrayEquals(rgb1, rgb2);
    }
}
