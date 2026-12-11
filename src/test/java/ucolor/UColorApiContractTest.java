package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.awt.color.ColorSpace;
import java.util.HashSet;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** Tests public value-object, alpha, compositing, color utility and collection contracts. */
class UColorApiContractTest {

    @BeforeEach
    void useDeterministicTerminalMode() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @AfterEach
    void restoreGlobalTerminalState() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
        UColor.resetTerminalPalette();
    }

    @Test
    void integerFactoriesClampAndHexAcceptsOnlyTheDocumentedLengths() {
        assertArrayEquals(new int[] {0, 255, 17}, UColor.rgb(-1, 300, 17).toRgb());
        assertArrayEquals(new int[] {255, 0, 17, 255}, UColor.rgba(300, -1, 17, 999).toRgba());
        assertArrayEquals(new int[] {255, 0, 17, 0}, UColor.rgba(300, -1, 17, -4).toRgba());

        assertArrayEquals(new int[] {170, 187, 204}, UColor.hex("abc").toRgb());
        assertArrayEquals(new int[] {170, 187, 204, 221}, UColor.hex("#AbCd").toRgba());
        assertArrayEquals(new int[] {17, 34, 51, 255}, UColor.hex("112233").toRgba());
        assertArrayEquals(new int[] {17, 34, 51, 128}, UColor.hex("#11223380").toRgba());
        assertEquals("#112233", UColor.hex("112233").toHex());
        assertEquals("#11223380", UColor.hex("#11223380").toHexWithAlpha());

        assertThrows(NullPointerException.class, () -> UColor.hex(null));
        for (String invalid : new String[] {"", "#", "12", "12345", "1234567", "123456789", "##123456", "#12xz56"}) {
            assertThrows(IllegalArgumentException.class, () -> UColor.hex(invalid));
        }
    }

    @Test
    void allDoubleAlphaFactoryFamiliesPreserveAlphaWithoutByteQuantization() {
        double alpha = 0.3141592653589793;
        UColor[] values = {
            UColor.hsla(20, 50, 50, alpha),
            UColor.srgb(0.2, 0.3, 0.4, alpha),
            UColor.linearSrgb(0.2, 0.3, 0.4, alpha),
            UColor.hwba(20, 10, 10, alpha),
            UColor.oklcha(0.6, 0.1, 20, alpha),
            UColor.oklaba(0.6, 0.1, -0.1, alpha),
            UColor.laba(60, 10, -10, alpha),
            UColor.lcha(60, 10, 20, alpha),
            UColor.cmyka(20, 30, 40, 10, alpha),
            UColor.displayP3(0.2, 0.3, 0.4, alpha),
            UColor.linearDisplayP3(0.2, 0.3, 0.4, alpha),
            UColor.a98Rgb(0.2, 0.3, 0.4, alpha),
            UColor.rec2020(0.2, 0.3, 0.4, alpha),
            UColor.proPhotoRgb(0.2, 0.3, 0.4, alpha),
            UColor.xyzD65(0.2, 0.3, 0.4, alpha),
            UColor.xyzD50(0.2, 0.3, 0.4, alpha),
            UColor.fromColorSpace(ColorSpace.getInstance(ColorSpace.CS_sRGB),
                new double[] {0.2, 0.3, 0.4}, alpha)
        };
        for (UColor value : values) assertEquals(alpha, value.alpha(), 0.0);
        assertEquals((int) Math.round(alpha * 255), values[1].toRgba()[3]);
        assertEquals(0.0, UColor.srgb(0, 0, 0, -1).alpha(), 0.0);
        assertEquals(1.0, UColor.srgb(0, 0, 0, 2).alpha(), 0.0);
    }

    @Test
    void conversionArraysAreFreshAndExposeTheDocumentedComponentOrder() {
        UColor color = UColor.srgb(0.2, 0.4, 0.6, 0.8);
        assertEquals(3, color.toRgb().length);
        assertEquals(4, color.toRgba().length);
        assertEquals(3, color.toSrgb().length);
        assertEquals(3, color.toLinearSrgb().length);
        assertEquals(3, color.toXyzD65().length);
        assertEquals(3, color.toXyzD50().length);
        assertEquals(3, color.toHsl().length);
        assertEquals(3, color.toDisplayP3().length);
        assertEquals(3, color.toLinearDisplayP3().length);
        assertEquals(3, color.toA98Rgb().length);
        assertEquals(3, color.toRec2020().length);
        assertEquals(3, color.toProPhotoRgb().length);
        assertEquals(3, color.toOklab().length);
        assertEquals(3, color.toOklch().length);
        assertEquals(3, color.toLab().length);
        assertEquals(3, color.toLch().length);
        assertEquals(4, color.toCmyk().length);

        int[] rgb = color.toRgb();
        int[] rgba = color.toRgba();
        double[] srgb = color.toSrgb();
        double[] xyz = color.toXyzD65();
        rgb[0] = -1;
        rgba[3] = -1;
        srgb[0] = -1;
        xyz[0] = -1;
        assertEquals(51, color.toRgb()[0]);
        assertEquals(204, color.toRgba()[3]);
        assertEquals(0.2, color.toSrgb()[0], 2e-7);
        assertTrue(color.toXyzD65()[0] > 0);
    }

    @Test
    void equalityHashingAndStringRepresentationUseTheStoredColorAndAlpha() {
        UColor first = UColor.rgb(1, 2, 3);
        UColor same = UColor.srgb(1 / 255.0, 2 / 255.0, 3 / 255.0);
        assertEquals(first, same);
        assertEquals(first.hashCode(), same.hashCode());
        assertEquals("UColor(r=1, g=2, b=3)", first.toString());
        assertEquals(first, first);
        assertNotEquals(first, UColor.rgba(1, 2, 3, 254));
        assertNotEquals(first, UColor.rgb(1, 2, 4));
        assertNotEquals(first, null);
        assertNotEquals(first, "not a color");

        UColor p3Green = UColor.displayP3(0, 1, 0);
        assertNotEquals(p3Green, UColor.rgb(0, 255, 0));
        assertTrue(p3Green.toString().startsWith("UColor(xyzD65=("));
    }

    @Test
    void compositingImplementsAlphaCompositingInLinearLight() {
        UColor red = UColor.rgb(255, 0, 0);
        UColor blue = UColor.rgb(0, 0, 255);
        assertEquals(red, red.compositeOn(blue));
        assertEquals(blue, UColor.rgba(255, 0, 0, 0).compositeOn(blue));
        assertArrayEquals(new int[] {0, 0, 0, 0},
            UColor.rgba(255, 0, 0, 0).compositeOn(UColor.rgba(0, 255, 0, 0)).toRgba());
        assertArrayEquals(new int[] {255, 187, 187, 255},
            UColor.rgba(255, 0, 0, 128).compositeOn(UColor.rgb(255, 255, 255)).toRgba());
        assertArrayEquals(new int[] {0, 0, 188, 255},
            UColor.rgba(0, 0, 255, 128).compositeOn(UColor.rgb(0, 0, 0)).toRgba());
        assertThrows(NullPointerException.class, () -> red.compositeOn(null));
    }

    @Test
    void mixIsOklabInterpolatedAlphaPremultipliedAndValidatesItsAmount() {
        UColor red = UColor.rgb(255, 0, 0);
        UColor blue = UColor.rgb(0, 0, 255);
        assertEquals(red, red.mix(blue, 0));
        assertEquals(blue, red.mix(blue, 1));
        assertNotEquals(red, red.mix(blue, 0.5));
        assertArrayEquals(new double[] {
            (red.toOklab()[0] + blue.toOklab()[0]) / 2,
            (red.toOklab()[1] + blue.toOklab()[1]) / 2,
            (red.toOklab()[2] + blue.toOklab()[2]) / 2
        }, red.mix(blue, 0.5).toOklab(), 2e-6);

        UColor transparentRed = UColor.rgba(255, 0, 0, 0);
        UColor half = transparentRed.mix(UColor.rgba(0, 0, 255, 255), 0.5);
        assertArrayEquals(new int[] {0, 0, 255, 128}, half.toRgba());
        assertArrayEquals(new int[] {0, 0, 0, 0},
            UColor.rgba(255, 0, 0, 0).mix(UColor.rgba(0, 255, 0, 0), 0.5).toRgba());

        assertThrows(NullPointerException.class, () -> red.mix(null, 0.5));
        for (double invalid : new double[] {-0.0001, 1.0001, Double.NaN, Double.POSITIVE_INFINITY}) {
            assertThrows(IllegalArgumentException.class, () -> red.mix(blue, invalid));
        }
    }

    @Test
    void lightnessAndChromaChangesRespectBoundsAndPreserveAlpha() {
        UColor source = UColor.srgb(0.4, 0.3, 0.2, 0.37);
        double[] sourceOklch = source.toOklch();
        UColor lighter = source.lighten(0.1);
        UColor darker = source.darken(0.1);
        UColor saturated = source.saturate(0.05);
        assertTrue(lighter.toOklch()[0] > sourceOklch[0]);
        assertTrue(darker.toOklch()[0] < sourceOklch[0]);
        assertTrue(saturated.toOklch()[1] > sourceOklch[1]);
        assertEquals(source.alpha(), lighter.alpha(), 0.0);
        assertEquals(source.alpha(), darker.alpha(), 0.0);
        assertEquals(source.alpha(), saturated.alpha(), 0.0);
        assertEquals(1.0, source.lighten(1).toOklch()[0], 2e-6);
        assertEquals(0.0, source.darken(1).toOklch()[0], 2e-6);
        assertEquals(0.0, source.saturate(-10).toOklch()[1], 2e-6);
        assertEquals(sourceOklch[0], source.lighten(0).toOklch()[0], 2e-6);
        assertEquals(sourceOklch[0], source.darken(0).toOklch()[0], 2e-6);
        assertThrows(IllegalArgumentException.class, () -> source.lighten(-0.01));
        assertThrows(IllegalArgumentException.class, () -> source.lighten(1.01));
        assertThrows(IllegalArgumentException.class, () -> source.darken(-0.01));
        assertThrows(IllegalArgumentException.class, () -> source.darken(1.01));
    }

    @Test
    void wcagContrastRequiresOpaqueColorsAndSelectsTheHigherContrastText() {
        UColor black = UColor.rgb(0, 0, 0);
        UColor white = UColor.rgb(255, 255, 255);
        UColor middleGray = UColor.rgb(128, 128, 128);
        assertEquals(0.0, black.relativeLuminance(), 0.0);
        assertEquals(1.0, white.relativeLuminance(), 1e-9);
        assertEquals(21.0, black.contrastRatio(white), 1e-12);
        assertEquals(21.0, white.contrastRatio(black), 1e-12);
        assertEquals(3.9494396480, middleGray.contrastRatio(white), 1e-8);
        assertEquals(black, white.bestTextColor());
        assertEquals(white, black.bestTextColor());
        assertEquals(black, UColor.rgb(200, 200, 200).bestTextColor());
        assertEquals(white, UColor.rgb(40, 50, 60).bestTextColor());
        assertThrows(NullPointerException.class, () -> white.contrastRatio(null));
        assertThrows(IllegalStateException.class, () -> UColor.rgba(1, 2, 3, 128).relativeLuminance());
        assertThrows(IllegalStateException.class,
            () -> UColor.rgba(1, 2, 3, 128).contrastRatio(white));
        assertThrows(IllegalStateException.class,
            () -> UColor.rgba(1, 2, 3, 128).bestTextColor());
    }

    @Test
    void gradientsAndRainbowPalettesHaveValidatedImmutableEndpoints() {
        UColor first = UColor.rgb(12, 34, 56);
        UColor last = UColor.rgb(210, 180, 90);
        List<UColor> singleton = UColor.gradient(first, last, 1);
        assertEquals(1, singleton.size());
        assertEquals(first, singleton.get(0));
        assertThrows(UnsupportedOperationException.class, () -> singleton.add(last));

        List<UColor> gradient = UColor.gradient(first, last, 9);
        assertEquals(9, gradient.size());
        assertEquals(first, gradient.get(0));
        assertEquals(last, gradient.get(8));
        assertThrows(UnsupportedOperationException.class, () -> gradient.set(1, first));
        assertThrows(IllegalArgumentException.class, () -> UColor.gradient(first, last, 0));
        assertThrows(IllegalArgumentException.class, () -> UColor.gradient(first, last, -1));
        assertThrows(NullPointerException.class, () -> UColor.gradient(null, last, 2));
        assertThrows(NullPointerException.class, () -> UColor.gradient(first, null, 2));

        List<UColor> rainbow = UColor.rainbow(24);
        assertEquals(24, rainbow.size());
        assertEquals(24, new HashSet<>(rainbow).size());
        assertNotEquals(rainbow.get(0), rainbow.get(23));
        assertThrows(UnsupportedOperationException.class, () -> rainbow.add(first));
        assertEquals(1, UColor.rainbow(1).size());
        assertThrows(IllegalArgumentException.class, () -> UColor.rainbow(0));
        assertThrows(IllegalArgumentException.class, () -> UColor.rainbow(-1));
    }
}
