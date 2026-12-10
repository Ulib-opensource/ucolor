package ucolor;

final class ColorConvert {

    private ColorConvert() {}

    private static final int[][] ANSI16_RGB = {
        {0, 0, 0},       // black
        {205, 0, 0},     // red
        {0, 205, 0},     // green
        {205, 205, 0},   // yellow
        {0, 0, 238},     // blue
        {205, 0, 205},   // magenta
        {0, 205, 205},   // cyan
        {229, 229, 229}, // white
        {127, 127, 127}, // bright black
        {255, 0, 0},     // bright red
        {0, 255, 0},     // bright green
        {255, 255, 0},   // bright yellow
        {92, 92, 255},   // bright blue
        {255, 0, 255},   // bright magenta
        {0, 255, 255},   // bright cyan
        {255, 255, 255}  // bright white
    };

    private static final int[][] XTERM256_RGB = buildXterm256Palette();
    private static final double[][] ANSI16_OKLAB = buildOklabTable(ANSI16_RGB);
    private static final double[][] XTERM256_OKLAB = buildOklabTable(XTERM256_RGB);

    static int clamp(int value, int min, int max) {
        return value < min ? min : (value > max ? max : value);
    }

    static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }

    /** Snaps floating-point matrix noise at unit-gamut endpoints. */
    static double snapUnit(double value) {
        double clamped = clamp(value, 0, 1);
        if (clamped < 1e-7) return 0;
        if (clamped > 1 - 1e-7) return 1;
        return clamped;
    }

    static void requireFinite(String name, double value) {
        if (!Double.isFinite(value)) {
            throw new IllegalArgumentException(name + " must be finite");
        }
    }

    // ── HSL ↔ RGB ──

    static int[] hslToRgb(double h, double s, double l) {
        return encodedRgbToBytes(hslToSrgb(h, s, l));
    }

    static double[] hslToSrgb(double h, double s, double l) {
        requireFinite("Hue", h);
        requireFinite("Saturation", s);
        requireFinite("Lightness", l);

        double sn = clamp(s, 0, 100) / 100.0;
        double ln = clamp(l, 0, 100) / 100.0;
        double hn = ((h % 360) + 360) % 360;

        double c = (1.0 - Math.abs(2.0 * ln - 1.0)) * sn;
        double x = c * (1.0 - Math.abs((hn / 60.0) % 2.0 - 1.0));
        double m = ln - c / 2.0;

        double rp, gp, bp;
        if (hn < 60)       { rp = c; gp = x; bp = 0; }
        else if (hn < 120) { rp = x; gp = c; bp = 0; }
        else if (hn < 180) { rp = 0; gp = c; bp = x; }
        else if (hn < 240) { rp = 0; gp = x; bp = c; }
        else if (hn < 300) { rp = x; gp = 0; bp = c; }
        else               { rp = c; gp = 0; bp = x; }

        return new double[] { rp + m, gp + m, bp + m };
    }

    static int[] encodedRgbToBytes(double[] rgb) {
        return new int[] {
            encodedChannelToByte(rgb[0]),
            encodedChannelToByte(rgb[1]),
            encodedChannelToByte(rgb[2])
        };
    }

    static int encodedChannelToByte(double value) {
        requireFinite("RGB channel", value);
        return (int) Math.round(clamp(value, 0, 1) * 255);
    }

    static double[] rgbToHsl(int r, int g, int b) {
        return rgbToHsl(r / 255.0, g / 255.0, b / 255.0);
    }

    static double[] rgbToHsl(double rn, double gn, double bn) {
        rn = snapUnit(rn);
        gn = snapUnit(gn);
        bn = snapUnit(bn);

        double cmax = Math.max(rn, Math.max(gn, bn));
        double cmin = Math.min(rn, Math.min(gn, bn));
        double delta = cmax - cmin;

        double l = (cmax + cmin) / 2.0;
        double h, s;

        if (delta == 0) {
            h = 0;
            s = 0;
        } else {
            s = delta / (1.0 - Math.abs(2.0 * l - 1.0));

            if (cmax == rn) {
                h = 60.0 * (((gn - bn) / delta) % 6.0);
            } else if (cmax == gn) {
                h = 60.0 * ((bn - rn) / delta + 2.0);
            } else {
                h = 60.0 * ((rn - gn) / delta + 4.0);
            }
            if (h < 0) h += 360.0;
        }

        return new double[] { h, s * 100.0, l * 100.0 };
    }

    // ── Linear sRGB ↔ XYZ D65 ──

    static double[] srgbToXyz(int r, int g, int b) {
        return srgbToXyz(r / 255.0, g / 255.0, b / 255.0);
    }

    static double[] srgbToXyz(double r, double g, double b) {
        requireFinite("sRGB red", r);
        requireFinite("sRGB green", g);
        requireFinite("sRGB blue", b);
        return linearSrgbToXyz(gammaDecode(r), gammaDecode(g), gammaDecode(b));
    }

    static double[] xyzD65ToSrgbEncoded(double x, double y, double z) {
        double[] linear = xyzD65ToLinearSrgb(x, y, z);
        return new double[] {
            gammaEncode(linear[0]),
            gammaEncode(linear[1]),
            gammaEncode(linear[2])
        };
    }

    static double[] linearSrgbToXyz(double r, double g, double b) {
        return new double[] {
            0.4123907993 * r + 0.3575843394 * g + 0.1804807884 * b,
            0.2126390059 * r + 0.7151686788 * g + 0.0721923154 * b,
            0.0193308187 * r + 0.1191947798 * g + 0.9505321522 * b
        };
    }

    static double[] xyzD65ToLinearSrgb(double x, double y, double z) {
        return new double[] {
             3.2409699419 * x - 1.5373831776 * y - 0.4986107603 * z,
            -0.9692436363 * x + 1.8759675015 * y + 0.0415550574 * z,
             0.0556300797 * x - 0.2039769589 * y + 1.0569715142 * z
        };
    }

    static int[] xyzD65ToSrgb(double x, double y, double z) {
        return encodedRgbToBytes(xyzD65ToSrgbEncoded(x, y, z));
    }

    // ── Display-P3 ↔ XYZ D65 ──

    static double[] displayP3ToXyz(double r, double g, double b) {
        requireFinite("Display-P3 red", r);
        requireFinite("Display-P3 green", g);
        requireFinite("Display-P3 blue", b);
        double pr = gammaDecode(r);
        double pg = gammaDecode(g);
        double pb = gammaDecode(b);
        return new double[] {
            0.4865709486 * pr + 0.2656676932 * pg + 0.1982172852 * pb,
            0.2289745641 * pr + 0.6917385218 * pg + 0.0792869141 * pb,
            0.0451133819 * pg + 1.0439443689 * pb
        };
    }

    static double[] xyzD65ToDisplayP3(double x, double y, double z) {
        double r =  2.4934969119 * x - 0.9313836179 * y - 0.4027107845 * z;
        double g = -0.8294889696 * x + 1.7626640603 * y + 0.0236246858 * z;
        double b =  0.0358458302 * x - 0.0761723893 * y + 0.9568845240 * z;
        return new double[] { gammaEncode(r), gammaEncode(g), gammaEncode(b) };
    }

    static double[] linearDisplayP3ToXyz(double r, double g, double b) {
        requireFinite("Linear Display-P3 red", r);
        requireFinite("Linear Display-P3 green", g);
        requireFinite("Linear Display-P3 blue", b);
        return new double[] {
            0.4865709486 * r + 0.2656676932 * g + 0.1982172852 * b,
            0.2289745641 * r + 0.6917385218 * g + 0.0792869141 * b,
            0.0451133819 * g + 1.0439443689 * b
        };
    }

    static double[] linearSrgbChannelsToXyz(double r, double g, double b) {
        return linearSrgbToXyz(r, g, b);
    }

    static double[] xyzD65ToLinearDisplayP3(double x, double y, double z) {
        return new double[] {
             2.4934969119 * x - 0.9313836179 * y - 0.4027107845 * z,
            -0.8294889696 * x + 1.7626640603 * y + 0.0236246858 * z,
             0.0358458302 * x - 0.0761723893 * y + 0.9568845240 * z
        };
    }

    // ── XYZ D50 ↔ D65 and CIE Lab ──

    static double[] xyzD50ToD65(double x, double y, double z) {
        return new double[] {
             0.9555766 * x - 0.0230393 * y + 0.0631636 * z,
            -0.0282895 * x + 1.0099416 * y + 0.0210077 * z,
             0.0122982 * x - 0.0204830 * y + 1.3299098 * z
        };
    }

    static double[] xyzD65ToD50(double x, double y, double z) {
        return new double[] {
             1.0478112 * x + 0.0228866 * y - 0.0501270 * z,
             0.0295424 * x + 0.9904844 * y - 0.0170491 * z,
            -0.0092345 * x + 0.0150436 * y + 0.7521316 * z
        };
    }

    static double[] proPhotoRgbToXyzD65(double r, double g, double b) {
        requireRgbFinite("ProPhoto RGB", r, g, b);
        double rl = proPhotoDecode(r);
        double gl = proPhotoDecode(g);
        double bl = proPhotoDecode(b);
        double x50 = 0.7976749 * rl + 0.1351917 * gl + 0.0313534 * bl;
        double y50 = 0.2880402 * rl + 0.7118741 * gl + 0.0000857 * bl;
        double z50 = 0.8252100 * bl;
        return xyzD50ToD65(x50, y50, z50);
    }

    static double[] xyzD65ToProPhotoRgb(double x, double y, double z) {
        double[] d50 = xyzD65ToD50(x, y, z);
        double r =  1.3459433 * d50[0] - 0.2556075 * d50[1] - 0.0511118 * d50[2];
        double g = -0.5445989 * d50[0] + 1.5081673 * d50[1] + 0.0205351 * d50[2];
        double b =  0.0000000 * d50[0] + 0.0000000 * d50[1] + 1.2118128 * d50[2];
        return new double[] { proPhotoEncode(r), proPhotoEncode(g), proPhotoEncode(b) };
    }

    static double[] a98RgbToXyzD65(double r, double g, double b) {
        requireRgbFinite("A98-RGB", r, g, b);
        double rl = signedPow(r, 563.0 / 256.0);
        double gl = signedPow(g, 563.0 / 256.0);
        double bl = signedPow(b, 563.0 / 256.0);
        return new double[] {
            0.5767309 * rl + 0.1855540 * gl + 0.1881852 * bl,
            0.2973769 * rl + 0.6273491 * gl + 0.0752741 * bl,
            0.0270343 * rl + 0.0706872 * gl + 0.9911085 * bl
        };
    }

    static double[] xyzD65ToA98Rgb(double x, double y, double z) {
        double r =  2.0413690 * x - 0.5649464 * y - 0.3446944 * z;
        double g = -0.9692660 * x + 1.8760108 * y + 0.0415560 * z;
        double b =  0.0134474 * x - 0.1183897 * y + 1.0154096 * z;
        return new double[] {
            signedPow(r, 256.0 / 563.0),
            signedPow(g, 256.0 / 563.0),
            signedPow(b, 256.0 / 563.0)
        };
    }

    static double[] rec2020RgbToXyzD65(double r, double g, double b) {
        requireRgbFinite("Rec. 2020", r, g, b);
        double rl = rec2020Decode(r);
        double gl = rec2020Decode(g);
        double bl = rec2020Decode(b);
        return new double[] {
            0.6369580483 * rl + 0.1446169036 * gl + 0.1688809752 * bl,
            0.2627002120 * rl + 0.6779980715 * gl + 0.0593017165 * bl,
            0.0280726930 * gl + 1.0609850577 * bl
        };
    }

    static double[] xyzD65ToRec2020(double x, double y, double z) {
        double r =  1.7166511880 * x - 0.3556707838 * y - 0.2533662814 * z;
        double g = -0.6666843518 * x + 1.6164812366 * y + 0.0157685458 * z;
        double b =  0.0176398574 * x - 0.0427706133 * y + 0.9421031212 * z;
        return new double[] { rec2020Encode(r), rec2020Encode(g), rec2020Encode(b) };
    }

    private static void requireRgbFinite(String space, double r, double g, double b) {
        requireFinite(space + " red", r);
        requireFinite(space + " green", g);
        requireFinite(space + " blue", b);
    }

    private static double signedPow(double value, double exponent) {
        return Math.copySign(Math.pow(Math.abs(value), exponent), value);
    }

    private static double proPhotoDecode(double value) {
        double abs = Math.abs(value);
        return Math.copySign(abs < 16.0 / 512.0 ? abs / 16.0 : Math.pow(abs, 1.8), value);
    }

    private static double proPhotoEncode(double value) {
        double abs = Math.abs(value);
        return Math.copySign(abs < 1.0 / 512.0 ? abs * 16.0 : Math.pow(abs, 1.0 / 1.8), value);
    }

    private static double rec2020Decode(double value) {
        double abs = Math.abs(value);
        double beta = 0.018053968510807;
        double alpha = 1.09929682680944;
        if (abs < 4.5 * beta) return value / 4.5;
        return Math.copySign(Math.pow((abs + alpha - 1) / alpha, 1 / 0.45), value);
    }

    private static double rec2020Encode(double value) {
        double abs = Math.abs(value);
        double beta = 0.018053968510807;
        double alpha = 1.09929682680944;
        if (abs < beta) return 4.5 * value;
        return Math.copySign(alpha * Math.pow(abs, 0.45) - (alpha - 1), value);
    }

    static double[] labToXyzD65(double lightness, double a, double b) {
        requireFinite("Lab lightness", lightness);
        requireFinite("Lab a", a);
        requireFinite("Lab b", b);
        double fy = (lightness + 16) / 116.0;
        double fx = fy + a / 500.0;
        double fz = fy - b / 200.0;
        double delta = 6.0 / 29.0;
        double x50 = 0.96422 * labInverse(fx, delta);
        double y50 = labInverse(fy, delta);
        double z50 = 0.82521 * labInverse(fz, delta);
        return xyzD50ToD65(x50, y50, z50);
    }

    static double[] xyzD65ToLab(double x, double y, double z) {
        double[] d50 = xyzD65ToD50(x, y, z);
        double delta = 6.0 / 29.0;
        double fx = labForward(d50[0] / 0.96422, delta);
        double fy = labForward(d50[1], delta);
        double fz = labForward(d50[2] / 0.82521, delta);
        return new double[] { 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz) };
    }

    static double[] lchToXyzD65(double lightness, double chroma, double hue) {
        requireFinite("LCH lightness", lightness);
        requireFinite("LCH chroma", chroma);
        requireFinite("LCH hue", hue);
        if (chroma < 0) throw new IllegalArgumentException("LCH chroma cannot be negative");
        double radians = Math.toRadians(((hue % 360) + 360) % 360);
        return labToXyzD65(lightness, chroma * Math.cos(radians), chroma * Math.sin(radians));
    }

    private static double labInverse(double value, double delta) {
        return value > delta ? value * value * value : 3 * delta * delta * (value - 4.0 / 29.0);
    }

    private static double labForward(double value, double delta) {
        double delta3 = delta * delta * delta;
        return value > delta3 ? Math.cbrt(value) : value / (3 * delta * delta) + 4.0 / 29.0;
    }

    // ── OKLab ↔ RGB / XYZ D65 ──

    static int[] oklchToRgb(double lightness, double chroma, double hue) {
        double[] xyz = oklchToXyzD65(lightness, chroma, hue);
        return xyzD65ToSrgb(xyz[0], xyz[1], xyz[2]);
    }

    static double[] oklchToXyzD65(double lightness, double chroma, double hue) {
        requireFinite("OKLCH lightness", lightness);
        requireFinite("OKLCH chroma", chroma);
        requireFinite("OKLCH hue", hue);
        if (chroma < 0) throw new IllegalArgumentException("OKLCH chroma cannot be negative");
        double radians = Math.toRadians(((hue % 360) + 360) % 360);
        return oklabToXyzD65(lightness, chroma * Math.cos(radians), chroma * Math.sin(radians));
    }

    static int[] oklabToRgb(double lightness, double a, double b) {
        double[] xyz = oklabToXyzD65(lightness, a, b);
        return xyzD65ToSrgb(xyz[0], xyz[1], xyz[2]);
    }

    static double[] oklabToXyzD65(double lightness, double a, double b) {
        double[] linear = oklabToLinearSrgb(lightness, a, b);
        return linearSrgbToXyz(linear[0], linear[1], linear[2]);
    }

    static double[] oklabToLinearSrgb(double lightness, double a, double b) {
        requireFinite("OKLab lightness", lightness);
        requireFinite("OKLab a", a);
        requireFinite("OKLab b", b);

        double lp = lightness + 0.3963377774 * a + 0.2158037573 * b;
        double mp = lightness - 0.1055613458 * a - 0.0638541728 * b;
        double sp = lightness - 0.0894841775 * a - 1.2914855480 * b;

        double ll = lp * lp * lp;
        double mm = mp * mp * mp;
        double ss = sp * sp * sp;
        return new double[] {
             4.0767416621 * ll - 3.3077115913 * mm + 0.2309699292 * ss,
            -1.2684380046 * ll + 2.6097574011 * mm - 0.3413193965 * ss,
            -0.0041960863 * ll - 0.7034186147 * mm + 1.7076147010 * ss
        };
    }

    static double[] rgbToOklab(int r, int g, int b) {
        return linearSrgbToOklab(gammaDecode(r / 255.0), gammaDecode(g / 255.0), gammaDecode(b / 255.0));
    }

    static double[] xyzD65ToOklab(double x, double y, double z) {
        double[] linear = xyzD65ToLinearSrgb(x, y, z);
        return linearSrgbToOklab(linear[0], linear[1], linear[2]);
    }

    static double[] linearSrgbToOklab(double r, double g, double b) {
        double ll = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b;
        double mm = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b;
        double ss = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b;

        double lp = Math.cbrt(ll);
        double mp = Math.cbrt(mm);
        double sp = Math.cbrt(ss);

        double lightness = 0.2104542553 * lp + 0.7936177850 * mp - 0.0040720468 * sp;
        double a = 1.9779984951 * lp - 2.4285922050 * mp + 0.4505937099 * sp;
        double bValue = 0.0259040371 * lp + 0.7827717662 * mp - 0.8086757660 * sp;
        return new double[] { lightness, a, bValue };
    }

    static double[] xyzD65ToOklch(double x, double y, double z) {
        double[] lab = xyzD65ToOklab(x, y, z);
        double chroma = Math.hypot(lab[1], lab[2]);
        double hue = chroma < 1e-12 ? 0 : Math.toDegrees(Math.atan2(lab[2], lab[1]));
        if (hue < 0) hue += 360.0;
        return new double[] { lab[0], chroma, hue };
    }

    static double[] rgbToOklch(int r, int g, int b) {
        double[] xyz = srgbToXyz(r, g, b);
        return xyzD65ToOklch(xyz[0], xyz[1], xyz[2]);
    }

    // ── CMYK ↔ RGB ──

    static int[] cmykToRgb(double c, double m, double y, double k) {
        return encodedRgbToBytes(cmykToSrgb(c, m, y, k));
    }

    static double[] cmykToSrgb(double c, double m, double y, double k) {
        requireFinite("Cyan", c);
        requireFinite("Magenta", m);
        requireFinite("Yellow", y);
        requireFinite("Key", k);
        double cn = clamp(c, 0, 100) / 100.0;
        double mn = clamp(m, 0, 100) / 100.0;
        double yn = clamp(y, 0, 100) / 100.0;
        double kn = clamp(k, 0, 100) / 100.0;
        return new double[] {
            (1 - cn) * (1 - kn),
            (1 - mn) * (1 - kn),
            (1 - yn) * (1 - kn)
        };
    }

    static double[] rgbToCmyk(int r, int g, int b) {
        return rgbToCmyk(r / 255.0, g / 255.0, b / 255.0);
    }

    static double[] rgbToCmyk(double rn, double gn, double bn) {
        rn = snapUnit(rn);
        gn = snapUnit(gn);
        bn = snapUnit(bn);
        double k = 1 - Math.max(rn, Math.max(gn, bn));
        if (k >= 1) return new double[] { 0, 0, 0, 100 };
        double divisor = 1 - k;
        return new double[] {
            ((1 - rn - k) / divisor) * 100,
            ((1 - gn - k) / divisor) * 100,
            ((1 - bn - k) / divisor) * 100,
            k * 100
        };
    }

    // ── Display-P3 ↔ sRGB ──

    static int[] displayP3ToRgb(double r, double g, double b) {
        double[] xyz = displayP3ToXyz(r, g, b);
        return xyzD65ToSrgb(xyz[0], xyz[1], xyz[2]);
    }

    static double[] rgbToDisplayP3(int r, int g, int b) {
        double[] xyz = srgbToXyz(r, g, b);
        return xyzD65ToDisplayP3(xyz[0], xyz[1], xyz[2]);
    }

    // ── ANSI palette mapping ──

    static int rgbTo256(int r, int g, int b) {
        return nearestPaletteIndex(r, g, b, XTERM256_OKLAB);
    }

    static int rgbTo16(int r, int g, int b) {
        return nearestPaletteIndex(r, g, b, ANSI16_OKLAB);
    }

    static int nearestPaletteIndex(int r, int g, int b, double[][] paletteOklab) {
        double[] color = rgbToOklab(r, g, b);
        int nearest = 0;
        double bestDistance = Double.POSITIVE_INFINITY;
        for (int i = 0; i < paletteOklab.length; i++) {
            double dL = color[0] - paletteOklab[i][0];
            double da = color[1] - paletteOklab[i][1];
            double db = color[2] - paletteOklab[i][2];
            double distance = dL * dL + da * da + db * db;
            if (distance < bestDistance) {
                bestDistance = distance;
                nearest = i;
            }
        }
        return nearest;
    }

    static int[][] standardAnsi16Palette() {
        return deepCopy(ANSI16_RGB);
    }

    static int[][] standardXterm256Palette() {
        return deepCopy(XTERM256_RGB);
    }

    static double[][] paletteToOklab(int[][] rgbPalette) {
        return buildOklabTable(rgbPalette);
    }

    private static int[][] deepCopy(int[][] source) {
        int[][] copy = new int[source.length][];
        for (int i = 0; i < source.length; i++) copy[i] = source[i].clone();
        return copy;
    }

    private static int[][] buildXterm256Palette() {
        int[][] palette = new int[256][3];
        for (int i = 0; i < 16; i++) {
            System.arraycopy(ANSI16_RGB[i], 0, palette[i], 0, 3);
        }

        int[] levels = { 0, 95, 135, 175, 215, 255 };
        for (int r = 0; r < 6; r++) {
            for (int g = 0; g < 6; g++) {
                for (int b = 0; b < 6; b++) {
                    int index = 16 + 36 * r + 6 * g + b;
                    palette[index] = new int[] { levels[r], levels[g], levels[b] };
                }
            }
        }
        for (int i = 0; i < 24; i++) {
            int gray = 8 + 10 * i;
            palette[232 + i] = new int[] { gray, gray, gray };
        }
        return palette;
    }

    private static double[][] buildOklabTable(int[][] rgbPalette) {
        double[][] table = new double[rgbPalette.length][3];
        for (int i = 0; i < rgbPalette.length; i++) {
            table[i] = rgbToOklab(rgbPalette[i][0], rgbPalette[i][1], rgbPalette[i][2]);
        }
        return table;
    }

    // Sign-preserving sRGB transfer functions also support extended-range CSS values.
    static double gammaEncode(double value) {
        double abs = Math.abs(value);
        if (abs <= 0.0031308) return 12.92 * value;
        return Math.copySign(1.055 * Math.pow(abs, 1.0 / 2.4) - 0.055, value);
    }

    static double gammaDecode(double value) {
        double abs = Math.abs(value);
        if (abs <= 0.04045) return value / 12.92;
        return Math.copySign(Math.pow((abs + 0.055) / 1.055, 2.4), value);
    }
}
