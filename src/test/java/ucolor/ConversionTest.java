package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class ConversionTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void rgbToHexAndBack() {
        UColor c = UColor.rgb(255, 100, 50);
        assertEquals("#FF6432", c.toHex());
        UColor c2 = UColor.hex(c.toHex());
        assertArrayEquals(c.toRgb(), c2.toRgb());
    }

    @Test
    void hexToRgb() {
        assertArrayEquals(new int[]{255, 100, 50}, UColor.hex("#FF6432").toRgb());
    }

    @Test
    void hexShorthandToRgb() {
        assertArrayEquals(new int[]{255, 0, 0}, UColor.hex("#F00").toRgb());
    }

    @Test
    void rgbToHslRoundTrip() {
        int[] orig = {173, 216, 230};
        UColor c = UColor.rgb(orig[0], orig[1], orig[2]);
        double[] hsl = c.toHsl();
        UColor c2 = UColor.hsl(hsl[0], hsl[1], hsl[2]);
        int[] result = c2.toRgb();
        for (int i = 0; i < 3; i++) {
            assertTrue(Math.abs(orig[i] - result[i]) <= 1,
                "Component " + i + ": expected ~" + orig[i] + " got " + result[i]);
        }
    }

    @Test
    void oklchRoundTrip() {
        int[] orig = {255, 100, 50};
        UColor c = UColor.rgb(orig[0], orig[1], orig[2]);
        double[] oklch = c.toOklch();
        UColor c2 = UColor.oklch(oklch[0], oklch[1], oklch[2]);
        int[] result = c2.toRgb();
        for (int i = 0; i < 3; i++) {
            assertTrue(Math.abs(orig[i] - result[i]) <= 2,
                "Component " + i + ": expected ~" + orig[i] + " got " + result[i]);
        }
    }

    @Test
    void cssToAllFormats() {
        UColor c = UColor.css("coral");
        assertArrayEquals(new int[]{255, 127, 80}, c.toRgb());
        assertEquals("#FF7F50", c.toHex());
        assertNotNull(c.toHsl());
        assertNotNull(c.toOklch());
    }
}
