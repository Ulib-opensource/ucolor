package ucolor;

import org.junit.jupiter.api.Test;

import java.awt.color.ColorSpace;
import java.awt.color.ICC_ColorSpace;
import java.awt.color.ICC_Profile;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.function.Supplier;

import static org.junit.jupiter.api.Assertions.*;

/** Deterministic numerical, range, precision and JDK color-management contract tests. */
class ColorConversionContractTest {

    @Test
    void sRgbPrimaryAndWhitePointsMatchTheD65ReferenceMatrix() {
        assertArrayEquals(new double[] {0, 0, 0}, UColor.rgb(0, 0, 0).toXyzD65(), 1e-12);
        assertArrayEquals(new double[] {0.4123907993, 0.2126390059, 0.0193308187},
            UColor.rgb(255, 0, 0).toXyzD65(), 1e-10);
        assertArrayEquals(new double[] {0.9504559271, 1.0000000001, 1.0890577509},
            UColor.rgb(255, 255, 255).toXyzD65(), 1e-9);
        assertArrayEquals(new double[] {1, 0, 0}, UColor.rgb(255, 0, 0).toSrgb(), 1e-9);
        assertArrayEquals(new double[] {1, 1, 1}, UColor.rgb(255, 255, 255).toSrgb(), 1e-9);
    }

    @Test
    void deterministicSamplesRoundTripAcrossTheRgbTransferCurves() {
        Random random = new Random(0x5EED_C0DEL);
        for (int i = 0; i < 96; i++) {
            double[] sample = {
                0.02 + 0.96 * random.nextDouble(),
                0.02 + 0.96 * random.nextDouble(),
                0.02 + 0.96 * random.nextDouble()
            };

            UColor encodedSrgb = UColor.srgb(sample[0], sample[1], sample[2]);
            assertArrayClose(sample, encodedSrgb.toSrgb(), 2e-7, "sRGB");
            double[] linear = encodedSrgb.toLinearSrgb();
            assertArrayClose(new double[] {
                ColorConvert.gammaDecode(sample[0]),
                ColorConvert.gammaDecode(sample[1]),
                ColorConvert.gammaDecode(sample[2])
            }, linear, 2e-7, "linear sRGB transfer");
            assertArrayClose(sample,
                UColor.linearSrgb(linear[0], linear[1], linear[2]).toSrgb(), 2e-7,
                "sRGB <-> linear sRGB");

            UColor displayP3 = UColor.displayP3(sample[0], sample[1], sample[2]);
            assertArrayClose(sample, displayP3.toDisplayP3(), 2e-6, "Display-P3");
            UColor linearP3 = UColor.linearDisplayP3(sample[0], sample[1], sample[2]);
            assertArrayClose(sample, linearP3.toLinearDisplayP3(), 2e-6, "linear Display-P3");
            double[] linearP3RoundTrip = linearP3.toLinearDisplayP3();
            assertArrayClose(sample,
                UColor.linearDisplayP3(linearP3RoundTrip[0], linearP3RoundTrip[1], linearP3RoundTrip[2])
                    .toLinearDisplayP3(),
                2e-6, "linear Display-P3 identity");

            assertArrayClose(sample,
                UColor.a98Rgb(sample[0], sample[1], sample[2]).toA98Rgb(),
                4e-5, "A98-RGB");
            assertArrayClose(sample,
                UColor.rec2020(sample[0], sample[1], sample[2]).toRec2020(),
                4e-5, "Rec. 2020");
            assertArrayClose(sample,
                UColor.proPhotoRgb(sample[0], sample[1], sample[2]).toProPhotoRgb(),
                4e-5, "ProPhoto RGB");
        }
    }

    @Test
    void extendedAndNegativeCoordinatesArePreservedByMathematicalProfiles() {
        assertArrayEquals(new double[] {1.2, -0.1, 0.5}, UColor.srgb(1.2, -0.1, 0.5).toSrgb(), 2e-7);
        assertArrayEquals(new double[] {1.2, -0.1, 0.5},
            UColor.linearSrgb(1.2, -0.1, 0.5).toLinearSrgb(), 2e-7);
        assertArrayEquals(new double[] {-0.2, 0.3, 1.1},
            UColor.displayP3(-0.2, 0.3, 1.1).toDisplayP3(), 2e-6);
        assertArrayEquals(new double[] {-0.1, 0.7, 1.1},
            UColor.a98Rgb(-0.1, 0.7, 1.1).toA98Rgb(), 4e-5);
        assertArrayEquals(new double[] {-0.1, 0.7, 1.1},
            UColor.rec2020(-0.1, 0.7, 1.1).toRec2020(), 4e-5);
        assertArrayEquals(new double[] {-0.05, 0.3, 1.2},
            UColor.proPhotoRgb(-0.05, 0.3, 1.2).toProPhotoRgb(), 4e-5);

        UColor outOfGamut = UColor.displayP3(1.2, -0.1, 0.5);
        assertTrue(outOfGamut.toSrgb()[0] > 1.0 || outOfGamut.toSrgb()[1] < 0.0);
        assertTrue(outOfGamut.toRgb()[0] >= 0 && outOfGamut.toRgb()[0] <= 255);
        assertTrue(outOfGamut.toRgb()[1] >= 0 && outOfGamut.toRgb()[1] <= 255);
    }

    @Test
    void d50D65LabLchOklabAndOklchRoundTripInDoublePrecision() {
        Random random = new Random(0xC010_4B1EL);
        for (int i = 0; i < 64; i++) {
            double x = random.nextDouble();
            double y = random.nextDouble();
            double z = random.nextDouble();
            UColor d65 = UColor.xyzD65(x, y, z);
            assertArrayClose(new double[] {x, y, z}, d65.toXyzD65(), 0, "XYZ D65");
            double[] d50 = d65.toXyzD50();
            assertArrayClose(new double[] {x, y, z},
                UColor.xyzD50(d50[0], d50[1], d50[2]).toXyzD65(),
                3e-6, "XYZ D50/D65 adaptation");
            UColor fromD50 = UColor.xyzD50(x, y, z);
            assertArrayClose(new double[] {x, y, z}, fromD50.toXyzD50(), 3e-6, "XYZ D50 accessor");

            double[] lab = d65.toLab();
            assertArrayClose(lab, UColor.lab(lab[0], lab[1], lab[2]).toLab(), 2e-4, "CIE Lab");
            double[] lch = d65.toLch();
            double[] lchRoundTrip = UColor.lch(lch[0], lch[1], lch[2]).toLch();
            assertEquals(lch[0], lchRoundTrip[0], 2e-4, "CIE LCH L");
            assertEquals(lch[1], lchRoundTrip[1], 2e-4, "CIE LCH C");
            if (lch[1] > 1e-8) assertHueClose(lch[2], lchRoundTrip[2], 2e-4, "CIE LCH hue");

            double[] oklab = d65.toOklab();
            assertArrayClose(oklab, UColor.oklab(oklab[0], oklab[1], oklab[2]).toOklab(),
                2e-6, "OKLab");
            double[] oklch = d65.toOklch();
            double[] oklchRoundTrip = UColor.oklch(oklch[0], oklch[1], oklch[2]).toOklch();
            assertEquals(oklch[0], oklchRoundTrip[0], 2e-6, "OKLCH L");
            assertEquals(oklch[1], oklchRoundTrip[1], 2e-6, "OKLCH C");
            if (oklch[1] > 1e-8) assertHueClose(oklch[2], oklchRoundTrip[2], 2e-4, "OKLCH hue");
        }
    }

    @Test
    void hslAndCmykOperationsHavePredictableRoundTripsAndEdges() {
        Random random = new Random(0x48534C4BL);
        for (int i = 0; i < 64; i++) {
            double hue = random.nextDouble() * 720 - 180;
            double saturation = 1 + random.nextDouble() * 98;
            double lightness = 1 + random.nextDouble() * 98;
            UColor hsl = UColor.hsl(hue, saturation, lightness);
            double[] recovered = hsl.toHsl();
            assertHueClose(((hue % 360) + 360) % 360, recovered[0], 1e-6, "HSL hue");
            assertEquals(saturation, recovered[1], 2e-7, "HSL saturation");
            assertEquals(lightness, recovered[2], 2e-7, "HSL lightness");
            assertArrayClose(hsl.toSrgb(),
                UColor.hsl(recovered[0], recovered[1], recovered[2]).toSrgb(), 2e-7, "HSL round trip");
        }

        assertArrayEquals(new double[] {0, 0, 0, 100}, UColor.rgb(0, 0, 0).toCmyk(), 1e-12);
        assertArrayEquals(new double[] {0, 100, 100, 0}, UColor.rgb(255, 0, 0).toCmyk(), 1e-10);
        assertArrayEquals(new double[] {100, 0, 100, 0}, UColor.rgb(0, 255, 0).toCmyk(), 1e-10);
        assertArrayEquals(new double[] {100, 100, 0, 0}, UColor.rgb(0, 0, 255).toCmyk(), 1e-10);
        assertArrayEquals(new int[] {0, 0, 0}, UColor.cmyk(50, 50, 50, 100).toRgb());
        assertArrayEquals(new int[] {255, 255, 255}, UColor.cmyk(0, 0, 0, 0).toRgb());
        assertArrayEquals(new int[] {0, 128, 255}, UColor.cmyk(100, 50, 0, 0).toRgb());
        assertArrayEquals(new int[] {0, 255, 255}, UColor.cmyk(120, -10, 0, 0).toRgb());
    }

    @Test
    void alphaIsFullPrecisionClampedAndKeptByColorOperations() {
        UColor color = UColor.displayP3(0.2, 0.4, 0.6, 0.123456789123);
        assertEquals(0.123456789123, color.alpha(), 0.0);
        assertEquals(31, color.toRgba()[3]);
        assertEquals(0.0, UColor.xyzD65(0.2, 0.3, 0.4, -3).alpha(), 0.0);
        assertEquals(1.0, UColor.xyzD65(0.2, 0.3, 0.4, 3).alpha(), 0.0);
        assertEquals(1.0, UColor.rgb(1, 2, 3).alpha(), 0.0);

        UColor background = UColor.rgba(10, 20, 30, 100);
        assertEquals(color.alpha(), color.lighten(0.1).alpha(), 0.0);
        assertEquals(color.alpha(), color.darken(0.1).alpha(), 0.0);
        assertEquals(color.alpha(), color.saturate(0.05).alpha(), 0.0);
        assertEquals(1.0 - (1 - color.alpha()) * (1 - background.alpha()),
            color.compositeOn(background).alpha(), 1e-15);
        assertEquals(0.5 * color.alpha() + 0.5 * background.alpha(), color.mix(background, 0.5).alpha(), 1e-15);
    }

    @Test
    void nonFiniteFactoryAndTransformationInputsAreRejected() {
        List<Supplier<UColor>> nonFiniteInputs = new ArrayList<>();
        double nan = Double.NaN;
        double infinity = Double.POSITIVE_INFINITY;
        nonFiniteInputs.add(() -> UColor.srgb(nan, 0, 0));
        nonFiniteInputs.add(() -> UColor.srgb(0, infinity, 0));
        nonFiniteInputs.add(() -> UColor.linearSrgb(0, 0, Double.NEGATIVE_INFINITY));
        nonFiniteInputs.add(() -> UColor.hsl(nan, 50, 50));
        nonFiniteInputs.add(() -> UColor.hwb(0, 50, infinity));
        nonFiniteInputs.add(() -> UColor.displayP3(nan, 0, 0));
        nonFiniteInputs.add(() -> UColor.linearDisplayP3(0, infinity, 0));
        nonFiniteInputs.add(() -> UColor.a98Rgb(0, 0, nan));
        nonFiniteInputs.add(() -> UColor.rec2020(0, infinity, 0));
        nonFiniteInputs.add(() -> UColor.proPhotoRgb(nan, 0, 0));
        nonFiniteInputs.add(() -> UColor.xyzD65(0, nan, 0));
        nonFiniteInputs.add(() -> UColor.xyzD50(0, 0, infinity));
        nonFiniteInputs.add(() -> UColor.lab(nan, 0, 0));
        nonFiniteInputs.add(() -> UColor.lch(50, infinity, 0));
        nonFiniteInputs.add(() -> UColor.oklab(0.5, 0, nan));
        nonFiniteInputs.add(() -> UColor.oklch(0.5, infinity, 0));
        nonFiniteInputs.add(() -> UColor.cmyk(0, 0, nan, 0));
        nonFiniteInputs.add(() -> UColor.srgb(0, 0, 0, nan));
        for (Supplier<UColor> invalid : nonFiniteInputs) {
            assertThrows(IllegalArgumentException.class, invalid::get);
        }

        UColor opaque = UColor.rgb(20, 30, 40);
        assertThrows(IllegalArgumentException.class, () -> opaque.mix(UColor.rgb(1, 2, 3), nan));
        assertThrows(IllegalArgumentException.class, () -> opaque.lighten(infinity));
        assertThrows(IllegalArgumentException.class, () -> opaque.darken(-infinity));
        assertThrows(IllegalArgumentException.class, () -> opaque.saturate(nan));
        assertThrows(IllegalArgumentException.class, () -> UColor.oklch(0.5, -0.1, 0));
        assertThrows(IllegalArgumentException.class, () -> UColor.lch(50, -1, 0));
    }

    @Test
    void jdkColorSpacesAndIccProfilesRoundTripThroughTheD50ConnectionSpace() {
        ColorSpace[] spaces = {
            ColorSpace.getInstance(ColorSpace.CS_sRGB),
            ColorSpace.getInstance(ColorSpace.CS_LINEAR_RGB),
            ColorSpace.getInstance(ColorSpace.CS_CIEXYZ),
            ColorSpace.getInstance(ColorSpace.CS_GRAY)
        };
        UColor source = UColor.rgb(73, 126, 201);
        for (ColorSpace space : spaces) {
            double[] nativeValues = source.toColorSpace(space);
            assertEquals(space.getNumComponents(), nativeValues.length);
            for (double value : nativeValues) assertTrue(Double.isFinite(value));
            UColor roundTrip = UColor.fromColorSpace(space, nativeValues, 0.37);
            assertArrayClose(nativeValues, roundTrip.toColorSpace(space), 3e-3,
                "JDK space " + space.getType());
            assertEquals(0.37, roundTrip.alpha(), 0.0);
        }

        ColorSpace srgb = ColorSpace.getInstance(ColorSpace.CS_sRGB);
        double[] values = {0.2, 0.4, 0.6};
        UColor converted = UColor.fromColorSpace(srgb, values, 0.625);
        values[0] = 0.99;
        assertEquals(0.625, converted.alpha(), 0.0);
        assertArrayEquals(new double[] {0.2, 0.4, 0.6}, converted.toColorSpace(srgb), 2e-3);

        ICC_Profile profile = ICC_Profile.getInstance(ColorSpace.CS_sRGB);
        UColor fromIcc = UColor.fromICCProfile(profile, new double[] {0.2, 0.4, 0.6}, 0.8);
        assertEquals(0.8, fromIcc.alpha(), 0.0);
        assertArrayEquals(new double[] {0.2, 0.4, 0.6}, fromIcc.toICCProfile(profile), 2e-3);
        assertArrayEquals(fromIcc.toColorSpace(new ICC_ColorSpace(profile)), fromIcc.toICCProfile(profile), 0.0);
    }

    @Test
    void invalidJdkColorSpaceAndIccInputsAreRejectedBeforeConversion() {
        ColorSpace srgb = ColorSpace.getInstance(ColorSpace.CS_sRGB);
        assertThrows(NullPointerException.class, () -> UColor.fromColorSpace(null, 0.1, 0.2, 0.3));
        assertThrows(NullPointerException.class, () -> UColor.fromColorSpace(srgb, (double[]) null, 1));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(srgb, new double[] {0.1, 0.2}));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(srgb, new double[] {0.1, Double.NaN, 0.3}));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(srgb, new double[] {0.1, Double.MAX_VALUE, 0.3}));
        assertThrows(NullPointerException.class, () -> UColor.rgb(1, 2, 3).toColorSpace(null));
        assertThrows(NullPointerException.class, () -> UColor.fromICCProfile(null, 0.1, 0.2, 0.3));
        assertThrows(NullPointerException.class,
            () -> UColor.fromICCProfile(ICC_Profile.getInstance(ColorSpace.CS_sRGB), (double[]) null, 1));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromICCProfile(ICC_Profile.getInstance(ColorSpace.CS_GRAY), 0.1, 0.2, 0.3));
        assertThrows(NullPointerException.class, () -> UColor.rgb(1, 2, 3).toICCProfile(null));
        assertThrows(NullPointerException.class, () -> UColor.rgb(1, 2, 3).toCmyk((ICC_Profile) null));
        assertThrows(NullPointerException.class, () -> UColor.cmyk(0, 0, 0, 0, (ICC_Profile) null));

        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(new StubColorSpace(null, new float[] {0, 0, 0}), 0, 0, 0));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(new StubColorSpace(new float[] {0, 0}, new float[] {0, 0, 0}), 0, 0, 0));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.fromColorSpace(new StubColorSpace(new float[] {Float.NaN, 0, 0},
                new float[] {0, 0, 0}), 0, 0, 0));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.rgb(1, 2, 3).toColorSpace(new StubColorSpace(
                new float[] {0, 0, 0}, new float[] {0, Float.POSITIVE_INFINITY, 0})));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.rgb(1, 2, 3).toColorSpace(new StubColorSpace(
                new float[] {0, 0, 0}, new float[] {0, 0})));
        assertThrows(IllegalArgumentException.class,
            () -> UColor.rgb(1, 2, 3).toColorSpace(new StubColorSpace(
                new float[] {0, 0, 0}, null)));
    }

    private static void assertArrayClose(double[] expected, double[] actual, double tolerance, String label) {
        assertEquals(expected.length, actual.length, label + " component count");
        for (int i = 0; i < expected.length; i++) {
            assertEquals(expected[i], actual[i], tolerance,
                label + " component " + i + ": expected " + expected[i] + " but got " + actual[i]);
        }
    }

    private static void assertHueClose(double expected, double actual, double tolerance, String label) {
        double difference = Math.abs(expected - actual) % 360;
        difference = Math.min(difference, 360 - difference);
        assertTrue(difference <= tolerance,
            label + ": expected hue " + expected + " but got " + actual + " (difference " + difference + ")");
    }

    private static final class StubColorSpace extends ColorSpace {
        private static final long serialVersionUID = 1L;

        private final float[] xyz;
        private final float[] nativeValues;

        StubColorSpace(float[] xyz, float[] nativeValues) {
            super(ColorSpace.TYPE_RGB, 3);
            this.xyz = xyz;
            this.nativeValues = nativeValues;
        }

        @Override
        public float[] toRGB(float[] colorvalue) {
            return new float[] {0, 0, 0};
        }

        @Override
        public float[] fromRGB(float[] rgbvalue) {
            return new float[] {0, 0, 0};
        }

        @Override
        public float[] toCIEXYZ(float[] colorvalue) {
            return xyz == null ? null : xyz.clone();
        }

        @Override
        public float[] fromCIEXYZ(float[] colorvalue) {
            return nativeValues == null ? null : nativeValues.clone();
        }
    }
}
