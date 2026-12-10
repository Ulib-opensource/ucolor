package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class ColorFeaturesTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @AfterEach
    void restoreMode() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void rgbaAndAlphaHexRoundTrip() {
        UColor color = UColor.hex("#F008");
        assertArrayEquals(new int[] {255, 0, 0, 136}, color.toRgba());
        assertEquals("#FF000088", color.toHexWithAlpha());
        assertArrayEquals(color.toRgba(), UColor.hex(color.toHexWithAlpha()).toRgba());
        assertEquals("#FF0000", color.toHex());
    }

    @Test
    void rgbaClampsAndAlphaParticipatesInEquality() {
        assertArrayEquals(new int[] {255, 0, 50, 255}, UColor.rgba(300, -1, 50, 300).toRgba());
        assertNotEquals(UColor.rgb(1, 2, 3), UColor.rgba(1, 2, 3, 254));
    }

    @Test
    void transparentCssKeywordAndHexAreSupported() {
        assertArrayEquals(new int[] {0, 0, 0, 0}, UColor.css("transparent").toRgba());
        assertArrayEquals(new int[] {17, 34, 51, 128}, UColor.hex("#11223380").toRgba());
    }

    @Test
    void alphaMustBeCompositedBeforePlainTerminalOutput() {
        UColor translucent = UColor.rgba(255, 0, 0, 128);
        assertThrows(IllegalStateException.class, translucent::fg);
        assertThrows(IllegalStateException.class, () -> translucent.wrap("text"));
        UColor.forceMode(ColorMode.NONE);
        assertEquals("text", translucent.wrap("text"));
    }

    @Test
    void compositeUsesLinearLightAndCanStyleAgainstAnExplicitBackground() {
        UColor translucentRed = UColor.rgba(255, 0, 0, 128);
        UColor white = UColor.rgb(255, 255, 255);
        UColor composite = translucentRed.compositeOn(white);
        assertArrayEquals(new int[] {255, 187, 187, 255}, composite.toRgba());

        UColor.forceMode(ColorMode.TRUE_COLOR);
        String styled = translucentRed.on(white).wrap("X");
        assertTrue(styled.contains("\033[38;2;255;187;187m"));
        assertTrue(styled.contains("\033[48;2;255;255;255m"));
    }

    @Test
    void cmykConversionsRoundTripPrimaryColorsAndBlack() {
        assertArrayEquals(new int[] {255, 0, 0}, UColor.cmyk(0, 100, 100, 0).toRgb());
        assertArrayEquals(new int[] {0, 0, 0}, UColor.cmyk(0, 0, 0, 100).toRgb());
        assertArrayEquals(new double[] {0, 100, 100, 0}, UColor.rgb(255, 0, 0).toCmyk(), 1e-9);
        assertArrayEquals(new double[] {0, 0, 0, 100}, UColor.rgb(0, 0, 0).toCmyk(), 1e-9);
    }

    @Test
    void displayP3ConvertsToAndFromSrgb() {
        assertArrayEquals(new int[] {255, 0, 0}, UColor.displayP3(1, 0, 0).toRgb());
        assertArrayEquals(new int[] {0, 255, 0}, UColor.displayP3(0, 1, 0).toRgb());

        UColor original = UColor.rgb(64, 128, 192);
        double[] p3 = original.toDisplayP3();
        int[] roundTrip = UColor.displayP3(p3[0], p3[1], p3[2]).toRgb();
        int[] expected = original.toRgb();
        for (int i = 0; i < 3; i++) {
            assertTrue(Math.abs(expected[i] - roundTrip[i]) <= 1,
                "Component " + i + " expected " + expected[i] + " but was " + roundTrip[i]);
        }
    }

    @Test
    void colorMixingAndPaletteHelpersWork() {
        UColor red = UColor.css("red");
        UColor blue = UColor.css("blue");
        assertEquals(red, red.mix(blue, 0));
        assertEquals(blue, red.mix(blue, 1));
        assertNotEquals(red, red.mix(blue, 0.5));
        assertThrows(IllegalArgumentException.class, () -> red.mix(blue, 1.1));

        List<UColor> gradient = UColor.gradient(red, blue, 5);
        assertEquals(5, gradient.size());
        assertEquals(red, gradient.get(0));
        assertEquals(blue, gradient.get(4));
        assertThrows(UnsupportedOperationException.class, () -> gradient.add(red));

        assertEquals(7, UColor.rainbow(7).size());
        assertThrows(IllegalArgumentException.class, () -> UColor.rainbow(0));
    }

    @Test
    void lightnessAndChromaUtilitiesUseOklch() {
        UColor source = UColor.rgb(120, 100, 80);
        double[] original = source.toOklch();
        assertTrue(source.lighten(0.1).toOklch()[0] > original[0]);
        assertTrue(source.darken(0.1).toOklch()[0] < original[0]);
        assertTrue(source.saturate(0.05).toOklch()[1] > original[1]);
        assertThrows(IllegalArgumentException.class, () -> source.lighten(1.1));
    }

    @Test
    void wcagContrastAndBestTextColorAreAvailableForOpaqueColors() {
        UColor black = UColor.rgb(0, 0, 0);
        UColor white = UColor.rgb(255, 255, 255);
        assertEquals(21.0, black.contrastRatio(white), 1e-12);
        assertEquals(black, white.bestTextColor());
        assertEquals(white, black.bestTextColor());
        assertThrows(IllegalStateException.class,
            () -> UColor.rgba(255, 255, 255, 128).relativeLuminance());
    }
}
