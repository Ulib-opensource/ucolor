package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.awt.color.ColorSpace;
import java.awt.color.ICC_Profile;

import static org.junit.jupiter.api.Assertions.*;

class ExpandedColorSupportTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
        UColor.resetTerminalPalette();
    }

    @AfterEach
    void cleanup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
        UColor.resetTerminalPalette();
    }

    @Test
    void displayP3ValuesSurviveAnSrgbPreview() {
        UColor p3Green = UColor.displayP3(0, 1, 0);
        assertArrayEquals(new int[] {0, 255, 0}, p3Green.toRgb());
        assertNotEquals(p3Green, UColor.rgb(0, 255, 0));
        assertArrayEquals(new double[] {0, 1, 0}, p3Green.toDisplayP3(), 1e-6);

        UColor parsedP3 = UColor.css("color(display-p3 1 0 0)");
        assertArrayEquals(new double[] {1, 0, 0}, parsedP3.toDisplayP3(), 1e-6);
        assertNotEquals(parsedP3, UColor.rgb(255, 0, 0));
    }

    @Test
    void cssColorFunctionsSupportModernSeparatorsAndAlpha() {
        assertArrayEquals(new int[] {255, 0, 128, 128},
            UColor.css("rgb(255 0 128 / 50%)").toRgba());
        assertArrayEquals(new int[] {0, 255, 0, 64},
            UColor.css("rgba(0, 255, 0, 0.25)").toRgba());
        assertArrayEquals(new int[] {0, 255, 0}, UColor.css("hsl(120deg 100% 50%)").toRgb());
        assertArrayEquals(new int[] {0, 255, 0}, UColor.css("hwb(120 0% 0%)").toRgb());

        UColor oklch = UColor.css("oklch(70% 0.1 40 / 50%)");
        assertEquals(128, oklch.toRgba()[3]);
        assertEquals(0.5, oklch.alpha(), 0);
        assertEquals(0.7, oklch.toOklch()[0], 1e-6);
        assertEquals(0.1, oklch.toOklch()[1], 1e-6);

        UColor fractional = UColor.css("rgb(127.5 10.25 20.5 / 10%)");
        assertArrayEquals(new double[] {0.5, 10.25 / 255.0, 20.5 / 255.0},
            fractional.toSrgb(), 1e-8);
        assertEquals(0.1, fractional.alpha(), 0);
    }

    @Test
    void extendedRgbChannelsAndAlphaRemainUnquantized() {
        UColor extended = UColor.srgb(1.2, -0.1, 0.5, 0.123456789);
        assertArrayEquals(new double[] {1.2, -0.1, 0.5}, extended.toSrgb(), 1e-7);
        assertEquals(0.123456789, extended.alpha(), 0);
        assertEquals(31, extended.toRgba()[3]);
        assertNotEquals(extended, UColor.srgb(1.2, -0.1, 0.5, 0.12345678));

        UColor p3 = UColor.displayP3(1.2, -0.1, 0.5);
        assertArrayEquals(new double[] {1.2, -0.1, 0.5}, p3.toDisplayP3(), 1e-7);
        assertTrue(p3.toRgb()[0] <= 255);
        assertTrue(p3.toRgb()[1] >= 0);

        UColor nearlyOpaque = UColor.srgb(1, 0, 0, 0.999);
        assertEquals(255, nearlyOpaque.toRgba()[3]);
        assertThrows(IllegalStateException.class, nearlyOpaque::fg);
    }

    @Test
    void rgbProfilesAndXyzRoundTripWithoutGamutClipping() {
        assertArrayEquals(new double[] {1.2, -0.1, 0.5},
            UColor.linearSrgb(1.2, -0.1, 0.5).toLinearSrgb(), 1e-7);
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.linearDisplayP3(0.2, 0.3, 0.4).toLinearDisplayP3(), 1e-7);
        assertArrayEquals(new double[] {-0.1, 0.7, 1.1},
            UColor.a98Rgb(-0.1, 0.7, 1.1).toA98Rgb(), 1e-6);
        assertArrayEquals(new double[] {0.012, 0.05, 0.4},
            UColor.rec2020(0.012, 0.05, 0.4).toRec2020(), 1e-6);
        assertArrayEquals(new double[] {-0.05, 0.3, 1.2},
            UColor.proPhotoRgb(-0.05, 0.3, 1.2).toProPhotoRgb(), 1e-6);
        assertArrayEquals(new double[] {0.25, 0.5, 0.75},
            UColor.xyzD50(0.25, 0.5, 0.75).toXyzD50(), 1e-7);
    }

    @Test
    void profileConversionsAreAvailableThroughTheJdkColorSpaceApi() {
        ColorSpace srgb = ColorSpace.getInstance(ColorSpace.CS_sRGB);
        double[] original = {0.2, 0.4, 0.6};
        UColor color = UColor.fromColorSpace(srgb, original);
        assertArrayEquals(original, color.toColorSpace(srgb), 2e-3);

        ICC_Profile profile = ICC_Profile.getInstance(ColorSpace.CS_sRGB);
        UColor fromProfile = UColor.fromICCProfile(profile, original);
        assertArrayEquals(original, fromProfile.toICCProfile(profile), 2e-3);
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(srgb, new double[] {0.2, 0.4}));
    }

    @Test
    void cssColorProfilesAndCieLabRoundTrip() {
        assertArrayEquals(new int[] {255, 255, 255}, UColor.css("lab(100% 0 0)").toRgb());
        assertArrayEquals(new int[] {188, 188, 188}, UColor.css("color(srgb-linear 0.5 0.5 0.5)").toRgb());
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(display-p3 0.2 0.3 0.4)").toDisplayP3(), 1e-6);
        for (String profile : new String[] {
            "srgb", "srgb-linear", "a98-rgb", "rec2020", "prophoto-rgb", "xyz-d65", "xyz-d50"
        }) {
            String white = "xyz-d50".equals(profile)
                ? "color(" + profile + " 0.96422 1 0.82521)"
                : ("xyz-d65".equals(profile)
                    ? "color(" + profile + " 0.95047 1 1.08883)"
                    : "color(" + profile + " 1 1 1)");
            assertArrayClose(new int[] {255, 255, 255}, UColor.css(white).toRgb(), 1);
        }
        assertThrows(IllegalArgumentException.class, () -> UColor.css("color(unknown-space 0 0 0)"));

        double[] lab = UColor.rgb(72, 130, 205).toLab();
        int[] roundTrip = UColor.lab(lab[0], lab[1], lab[2]).toRgb();
        assertArrayClose(new int[] {72, 130, 205}, roundTrip, 1);
    }

    @Test
    void cmykIccOverloadsRejectNonCmykProfilesClearly() {
        ICC_Profile srgbProfile = ICC_Profile.getInstance(ColorSpace.CS_sRGB);
        assertThrows(IllegalArgumentException.class,
            () -> UColor.cmyk(0, 100, 100, 0, srgbProfile));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.rgb(20, 30, 40).toCmyk(srgbProfile));
    }

    @Test
    void customTerminalPalettesAreSupportedAndCopied() {
        int[][] ansi16 = new int[16][3];
        ansi16[1] = new int[] {255, 0, 0};
        TerminalPalette custom16 = TerminalPalette.ansi16(ansi16);
        ansi16[1][0] = 0; // The immutable palette must not retain caller-owned arrays.
        UColor.setTerminalPalette(custom16);
        UColor.forceMode(ColorMode.COLORS_16);
        assertEquals("\033[31m", UColor.rgb(255, 0, 0).fg());

        int[][] custom256 = new int[256][3];
        custom256[42] = new int[] {255, 0, 0};
        UColor.setTerminalPalette(TerminalPalette.of(new int[16][3], custom256));
        UColor.forceMode(ColorMode.COLORS_256);
        assertEquals("\033[38;5;42m", UColor.rgb(255, 0, 0).fg());
    }

    @Test
    void stripsControlSequencesAndCalculatesTerminalCellWidths() {
        String ansi = "\033[31mred\033[0m";
        assertEquals("red", UColor.strip(ansi));
        assertEquals("red", UColor.strip("\033]8;;https://example.com\033\\red\033]8;;\033\\"));
        assertEquals("done", UColor.strip("\033[2Jdone"));
        assertEquals("ok", UColor.strip("\033]title\007\033[31mok"));
        assertEquals("", UColor.strip("\033]incomplete OSC"));
        assertEquals("text", UColor.strip("\033Pignored DCS\033\\text"));
        assertEquals("plain", UColor.strip("\0337plain\0338"));
        assertEquals(3, UColor.visibleLength(ansi));
        assertEquals(1, UColor.visibleLength("e\u0301"));
        assertEquals(2, UColor.visibleLength("中"));
        assertEquals(2, UColor.visibleLength("👩‍💻"));
        assertEquals(2, UColor.visibleLength("❤️"));
        assertEquals(6, UColor.visibleLength("alpha\nlonger"));
    }

    @Test
    void escapesControlInjectionAndGeneratesSafeOsc8Links() {
        assertEquals("A␛[31mB", UColor.escapeAnsi("A\033[31mB"));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.link("open", "https://example.com\033]8;;bad"));

        UColor.forceMode(ColorMode.TRUE_COLOR);
        String link = UColor.link("open", "https://example.com");
        assertTrue(link.startsWith("\033]8;;https://example.com\033\\"));
        assertEquals("open", UColor.strip(link));
        UColor.forceMode(ColorMode.NONE);
        assertEquals("open", UColor.link("open", "https://example.com"));
    }

    private static void assertArrayClose(int[] expected, int[] actual, int tolerance) {
        assertEquals(expected.length, actual.length);
        for (int i = 0; i < expected.length; i++) {
            assertTrue(Math.abs(expected[i] - actual[i]) <= tolerance,
                "component " + i + ": expected " + expected[i] + " got " + actual[i]);
        }
    }
}
