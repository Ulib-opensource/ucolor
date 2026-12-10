package ucolor;

import java.awt.color.ColorSpace;
import java.awt.color.ICC_ColorSpace;
import java.awt.color.ICC_Profile;
import java.io.PrintStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;

/**
 * Immutable D65 color value with terminal styling and color-space conversion helpers.
 * Colors are stored as XYZ doubles and normalized double-precision alpha; integer sRGB
 * accessors are convenience views. ANSI terminals cannot encode wide gamut or alpha.
 */
public final class UColor {

    private static final String ESC = "\033[";
    private static final String RESET_SEQ = ESC + "0m";

    private static volatile ColorMode currentMode = ColorMode.AUTO;
    private static volatile TerminalPalette terminalPalette = TerminalPalette.standard();

    // Linear-light D65 XYZ is the canonical representation. Keeping it as doubles
    // avoids silently losing wide-gamut colors when a caller creates Display-P3.
    private final double x;
    private final double y;
    private final double z;
    // Cached 8-bit sRGB view used by ANSI, hex and legacy conversion methods.
    private final int r;
    private final int g;
    private final int b;
    private final double alpha;
    private final int a;
    private final String fgSeq;
    private final String bgSeq;

    private UColor(int r, int g, int b, int alphaByte) {
        this(ColorConvert.srgbToXyz(
            ColorConvert.clamp(r, 0, 255),
            ColorConvert.clamp(g, 0, 255),
            ColorConvert.clamp(b, 0, 255)
        ), alphaByte / 255.0);
    }

    private UColor(double[] xyzD65, double alpha) {
        this(xyzD65[0], xyzD65[1], xyzD65[2], alpha);
    }

    private UColor(double x, double y, double z, double alpha) {
        ColorConvert.requireFinite("XYZ D65 X", x);
        ColorConvert.requireFinite("XYZ D65 Y", y);
        ColorConvert.requireFinite("XYZ D65 Z", z);
        this.x = x;
        this.y = y;
        this.z = z;
        ColorConvert.requireFinite("Alpha", alpha);
        this.alpha = ColorConvert.clamp(alpha, 0, 1);
        this.a = (int) Math.round(this.alpha * 255);
        int[] srgb = ColorConvert.xyzD65ToSrgb(x, y, z);
        this.r = srgb[0];
        this.g = srgb[1];
        this.b = srgb[2];
        this.fgSeq = buildFg(r, g, b);
        this.bgSeq = buildBg(r, g, b);
    }

    // ── Factory methods ──

    public static UColor rgb(int r, int g, int b) {
        return rgba(r, g, b, 255);
    }

    /** Creates an sRGB color. All four integer channels are clamped to [0, 255]. */
    public static UColor rgba(int r, int g, int b, int a) {
        return new UColor(
            ColorConvert.clamp(r, 0, 255),
            ColorConvert.clamp(g, 0, 255),
            ColorConvert.clamp(b, 0, 255),
            ColorConvert.clamp(a, 0, 255)
        );
    }

    /** Accepts #RGB, #RGBA, #RRGGBB or CSS-style #RRGGBBAA (the alpha is last). */
    public static UColor hex(String hex) {
        Objects.requireNonNull(hex, "hex");
        String value = hex.startsWith("#") ? hex.substring(1) : hex;
        int length = value.length();
        if (length == 3 || length == 4) {
            StringBuilder expanded = new StringBuilder(length * 2);
            for (int i = 0; i < length; i++) {
                expanded.append(value.charAt(i)).append(value.charAt(i));
            }
            value = expanded.toString();
        }
        if (value.length() == 6) value += "FF";
        if (value.length() != 8 || !value.matches("[0-9A-Fa-f]{8}")) {
            throw new IllegalArgumentException("Invalid hex color: " + hex);
        }
        return new UColor(
            Integer.parseInt(value.substring(0, 2), 16),
            Integer.parseInt(value.substring(2, 4), 16),
            Integer.parseInt(value.substring(4, 6), 16),
            Integer.parseInt(value.substring(6, 8), 16)
        );
    }

    /** Parses CSS named colors, hex colors and CSS Color 4 color functions. */
    public static UColor css(String value) {
        return CssColorParser.parse(value);
    }

    /** Creates an sRGB color from HSL values; hue is in degrees and S/L are percentages. */
    public static UColor hsl(double h, double s, double l) {
        return hsla(h, s, l, 1.0);
    }

    /** Alpha is normalized to [0, 1]; hue wraps and saturation/lightness are clamped. */
    public static UColor hsla(double h, double s, double l, double alpha) {
        double[] rgb = ColorConvert.hslToSrgb(h, s, l);
        return srgb(rgb[0], rgb[1], rgb[2], alpha);
    }

    /** Creates an sRGB color from normalized encoded channels; extended values are preserved. */
    public static UColor srgb(double red, double green, double blue) {
        return srgb(red, green, blue, 1.0);
    }

    /** sRGB channels use the encoded transfer curve; alpha is normalized to [0, 1]. */
    public static UColor srgb(double red, double green, double blue, double alpha) {
        return new UColor(ColorConvert.srgbToXyz(red, green, blue), alpha);
    }

    /** Creates a linear-sRGB color; extended-range channels are preserved. */
    public static UColor linearSrgb(double red, double green, double blue) {
        return linearSrgb(red, green, blue, 1.0);
    }

    /** Linear-sRGB channels are not gamma encoded; alpha is normalized to [0, 1]. */
    public static UColor linearSrgb(double red, double green, double blue, double alpha) {
        ColorConvert.requireFinite("Linear sRGB red", red);
        ColorConvert.requireFinite("Linear sRGB green", green);
        ColorConvert.requireFinite("Linear sRGB blue", blue);
        return new UColor(ColorConvert.linearSrgbToXyz(red, green, blue), alpha);
    }

    /** Creates an sRGB color from HWB values; whiteness and blackness are percentages. */
    public static UColor hwb(double hue, double whiteness, double blackness) {
        return hwba(hue, whiteness, blackness, 1.0);
    }

    /** Alpha is normalized to [0, 1]; HWB whiteness and blackness are clamped percentages. */
    public static UColor hwba(double hue, double whiteness, double blackness, double alpha) {
        ColorConvert.requireFinite("Hue", hue);
        ColorConvert.requireFinite("Whiteness", whiteness);
        ColorConvert.requireFinite("Blackness", blackness);
        double white = ColorConvert.clamp(whiteness, 0, 100) / 100.0;
        double black = ColorConvert.clamp(blackness, 0, 100) / 100.0;
        double total = white + black;
        if (total >= 1) {
            double gray = total == 0 ? 0 : white / total;
            return srgb(gray, gray, gray, alpha);
        }
        double[] pure = ColorConvert.hslToSrgb(hue, 100, 50);
        double scale = 1 - total;
        return srgb(pure[0] * scale + white, pure[1] * scale + white,
            pure[2] * scale + white, alpha);
    }

    /** Creates an OKLab color without clipping it to the sRGB gamut. */
    public static UColor oklab(double lightness, double a, double b) {
        return new UColor(ColorConvert.oklabToXyzD65(lightness, a, b), 1.0);
    }

    /** Creates an OKLCH color without clipping it to the sRGB gamut. */
    public static UColor oklch(double lightness, double chroma, double hue) {
        return new UColor(ColorConvert.oklchToXyzD65(lightness, chroma, hue), 1.0);
    }

    /** Alpha is normalized to [0, 1]. The wide-gamut XYZ value is preserved. */
    public static UColor oklcha(double lightness, double chroma, double hue, double alpha) {
        return new UColor(ColorConvert.oklchToXyzD65(lightness, chroma, hue), alpha);
    }

    /** Alpha is normalized to [0, 1]. */
    public static UColor oklaba(double lightness, double a, double b, double alpha) {
        return new UColor(ColorConvert.oklabToXyzD65(lightness, a, b), alpha);
    }

    /** Creates a CIE Lab D50 color and stores its chromatically-adapted XYZ D65 value. */
    public static UColor lab(double lightness, double a, double b) {
        return new UColor(ColorConvert.labToXyzD65(lightness, a, b), 1.0);
    }

    /** Alpha is normalized to [0, 1]. */
    public static UColor laba(double lightness, double a, double b, double alpha) {
        return new UColor(ColorConvert.labToXyzD65(lightness, a, b), alpha);
    }

    /** Creates a CIE LCH D50 color; hue is in degrees and chroma is non-negative. */
    public static UColor lch(double lightness, double chroma, double hue) {
        return new UColor(ColorConvert.lchToXyzD65(lightness, chroma, hue), 1.0);
    }

    /** Alpha is normalized to [0, 1]. */
    public static UColor lcha(double lightness, double chroma, double hue, double alpha) {
        return new UColor(ColorConvert.lchToXyzD65(lightness, chroma, hue), alpha);
    }

    /**
     * Creates a color from CMYK percentages using a generic device-independent
     * approximation. Use the ICC_Profile overload when accurate print conversion
     * is required.
     */
    public static UColor cmyk(double c, double m, double y, double k) {
        double[] rgb = ColorConvert.cmykToSrgb(c, m, y, k);
        return srgb(rgb[0], rgb[1], rgb[2]);
    }

    /** CMYK channels are percentages; alpha is normalized to [0, 1]. */
    public static UColor cmyka(double c, double m, double y, double k, double alpha) {
        double[] rgb = ColorConvert.cmykToSrgb(c, m, y, k);
        return srgb(rgb[0], rgb[1], rgb[2], alpha);
    }

    /** Converts CMYK percentages through a supplied four-channel ICC profile. */
    public static UColor cmyk(double c, double m, double y, double k, ICC_Profile profile) {
        return cmyka(c, m, y, k, 1, profile);
    }

    /** Converts CMYK percentages through a supplied four-channel ICC profile. */
    public static UColor cmyka(double c, double m, double y, double k, double alpha, ICC_Profile profile) {
        return fromColorSpace(requireCmykColorSpace(profile), normalizedCmyk(c, m, y, k), alpha);
    }

    /** Creates a Display-P3 color without clipping extended-range channels. */
    public static UColor displayP3(double r, double g, double b) {
        return displayP3(r, g, b, 1.0);
    }

    /** Display-P3 channels may be outside [0, 1]; alpha is normalized to [0, 1]. */
    public static UColor displayP3(double r, double g, double b, double alpha) {
        return new UColor(ColorConvert.displayP3ToXyz(r, g, b), alpha);
    }

    /** Creates a linear Display-P3 color without clipping extended-range channels. */
    public static UColor linearDisplayP3(double r, double g, double b) {
        return linearDisplayP3(r, g, b, 1.0);
    }

    /** Linear Display-P3 channels are not gamma encoded; alpha is normalized to [0, 1]. */
    public static UColor linearDisplayP3(double r, double g, double b, double alpha) {
        return new UColor(ColorConvert.linearDisplayP3ToXyz(r, g, b), alpha);
    }

    /** Creates a color from Adobe RGB (1998), preserving extended-range channels. */
    public static UColor a98Rgb(double r, double g, double b) {
        return a98Rgb(r, g, b, 1.0);
    }

    /** A98-RGB channels may be outside [0, 1]; alpha is normalized to [0, 1]. */
    public static UColor a98Rgb(double r, double g, double b, double alpha) {
        return new UColor(ColorConvert.a98RgbToXyzD65(r, g, b), alpha);
    }

    /** Creates a Rec. 2020 color, preserving extended-range channels. */
    public static UColor rec2020(double r, double g, double b) {
        return rec2020(r, g, b, 1.0);
    }

    /** Rec. 2020 channels may be outside [0, 1]; alpha is normalized to [0, 1]. */
    public static UColor rec2020(double r, double g, double b, double alpha) {
        return new UColor(ColorConvert.rec2020RgbToXyzD65(r, g, b), alpha);
    }

    /** Creates a ProPhoto RGB color, preserving extended-range channels. */
    public static UColor proPhotoRgb(double r, double g, double b) {
        return proPhotoRgb(r, g, b, 1.0);
    }

    /** ProPhoto RGB channels may be outside [0, 1]; alpha is normalized to [0, 1]. */
    public static UColor proPhotoRgb(double r, double g, double b, double alpha) {
        return new UColor(ColorConvert.proPhotoRgbToXyzD65(r, g, b), alpha);
    }

    /** Creates a linear-light XYZ D65 color. */
    public static UColor xyzD65(double x, double y, double z) {
        return xyzD65(x, y, z, 1.0);
    }

    /** Creates a linear-light XYZ D65 color with normalized alpha. */
    public static UColor xyzD65(double x, double y, double z, double alpha) {
        return new UColor(x, y, z, alpha);
    }

    /** Creates a color from CIE XYZ D50, adapting its white point to D65. */
    public static UColor xyzD50(double x, double y, double z) {
        return xyzD50(x, y, z, 1.0);
    }

    /** Creates a color from CIE XYZ D50 with normalized alpha. */
    public static UColor xyzD50(double x, double y, double z, double alpha) {
        return new UColor(ColorConvert.xyzD50ToD65(x, y, z), alpha);
    }

    static UColor fromXyzD65(double x, double y, double z, double alpha) {
        return new UColor(x, y, z, alpha);
    }

    /**
     * Creates a color from any JDK ColorSpace. Components use that ColorSpace's
     * native coordinate units; its CIEXYZ connection space is adapted from D50 to D65.
     */
    public static UColor fromColorSpace(ColorSpace colorSpace, double... components) {
        return fromColorSpace(colorSpace, components, 1.0);
    }

    /** Creates a color from any JDK ColorSpace and a normalized alpha value. */
    public static UColor fromColorSpace(ColorSpace colorSpace, double[] components, double alpha) {
        Objects.requireNonNull(colorSpace, "colorSpace");
        Objects.requireNonNull(components, "components");
        if (components.length != colorSpace.getNumComponents()) {
            throw new IllegalArgumentException("Expected " + colorSpace.getNumComponents()
                + " components for " + colorSpace.getClass().getSimpleName());
        }
        float[] nativeValues = toFiniteFloatArray(components, "Color-space component");
        float[] xyzD50 = colorSpace.toCIEXYZ(nativeValues);
        requireThreeFinite(xyzD50, "ColorSpace.toCIEXYZ");
        double[] xyzD65 = ColorConvert.xyzD50ToD65(xyzD50[0], xyzD50[1], xyzD50[2]);
        return new UColor(xyzD65, alpha);
    }

    /** Creates a color from normalized native channel values in an ICC profile. */
    public static UColor fromICCProfile(ICC_Profile profile, double... components) {
        Objects.requireNonNull(profile, "profile");
        return fromColorSpace(new ICC_ColorSpace(profile), components);
    }

    /** Creates a color from an ICC profile with normalized alpha. */
    public static UColor fromICCProfile(ICC_Profile profile, double[] components, double alpha) {
        Objects.requireNonNull(profile, "profile");
        return fromColorSpace(new ICC_ColorSpace(profile), components, alpha);
    }

    /**
     * Converts this color to a JDK ColorSpace. Returned components use that
     * ColorSpace's native units; the D65 value is adapted to its D50 XYZ PCS.
     */
    public double[] toColorSpace(ColorSpace colorSpace) {
        Objects.requireNonNull(colorSpace, "colorSpace");
        double[] xyzD50 = ColorConvert.xyzD65ToD50(x, y, z);
        float[] nativeValues = colorSpace.fromCIEXYZ(toFiniteFloatArray(xyzD50, "XYZ D50"));
        if (nativeValues == null || nativeValues.length != colorSpace.getNumComponents()) {
            throw new IllegalArgumentException("ColorSpace.fromCIEXYZ returned an invalid component array");
        }
        double[] result = new double[nativeValues.length];
        for (int i = 0; i < nativeValues.length; i++) {
            if (!Float.isFinite(nativeValues[i])) {
                throw new IllegalArgumentException("ColorSpace.fromCIEXYZ returned a non-finite component");
            }
            result[i] = nativeValues[i];
        }
        return result;
    }

    /** Converts this color to normalized native channel values in an ICC profile. */
    public double[] toICCProfile(ICC_Profile profile) {
        Objects.requireNonNull(profile, "profile");
        return toColorSpace(new ICC_ColorSpace(profile));
    }

    // ── Conversion ──

    public int[] toRgb() {
        return new int[] { r, g, b };
    }

    /** Returns RGB and alpha as integer channels in [0, 255]. */
    public int[] toRgba() {
        return new int[] { r, g, b, a };
    }

    /** Returns alpha at full internal precision, normalized to [0, 1]. */
    public double alpha() {
        return alpha;
    }

    /** Returns encoded sRGB coordinates without gamut clipping; channels may be outside [0, 1]. */
    public double[] toSrgb() {
        return ColorConvert.xyzD65ToSrgbEncoded(x, y, z);
    }

    /** Returns linear-light sRGB coordinates without gamut clipping. */
    public double[] toLinearSrgb() {
        return ColorConvert.xyzD65ToLinearSrgb(x, y, z);
    }

    /** Returns linear-light XYZ D65 coordinates. */
    public double[] toXyzD65() {
        return new double[] { x, y, z };
    }

    /** Returns XYZ D50 after chromatic adaptation. */
    public double[] toXyzD50() {
        return ColorConvert.xyzD65ToD50(x, y, z);
    }

    /** Returns #RRGGBB. Use {@link #toHexWithAlpha()} to include the alpha channel. */
    public String toHex() {
        return String.format(Locale.ROOT, "#%02X%02X%02X", r, g, b);
    }

    /** Returns CSS-style #RRGGBBAA, including FF for opaque colors. */
    public String toHexWithAlpha() {
        return String.format(Locale.ROOT, "#%02X%02X%02X%02X", r, g, b, a);
    }

    /** Returns HSL of the clipped sRGB view as [h, s, l]. */
    public double[] toHsl() {
        double[] encoded = toSrgb();
        return ColorConvert.rgbToHsl(
            ColorConvert.clamp(encoded[0], 0, 1),
            ColorConvert.clamp(encoded[1], 0, 1),
            ColorConvert.clamp(encoded[2], 0, 1));
    }

    /** Returns linear Display-P3 channels without gamut clipping. */
    public double[] toLinearDisplayP3() {
        return ColorConvert.xyzD65ToLinearDisplayP3(x, y, z);
    }

    /** Returns encoded Display-P3 channels without gamut clipping. */
    public double[] toDisplayP3() {
        return ColorConvert.xyzD65ToDisplayP3(x, y, z);
    }

    /** Returns Adobe RGB (1998) coordinates, including extended-range values. */
    public double[] toA98Rgb() {
        return ColorConvert.xyzD65ToA98Rgb(x, y, z);
    }

    /** Returns Rec. 2020 coordinates, including extended-range values. */
    public double[] toRec2020() {
        return ColorConvert.xyzD65ToRec2020(x, y, z);
    }

    /** Returns ProPhoto RGB coordinates, including extended-range values. */
    public double[] toProPhotoRgb() {
        return ColorConvert.xyzD65ToProPhotoRgb(x, y, z);
    }

    /** Returns OKLab as [L, a, b]. */
    public double[] toOklab() {
        return ColorConvert.xyzD65ToOklab(x, y, z);
    }

    /** Returns OKLCH as [L, C, h], with hue in degrees. */
    public double[] toOklch() {
        return ColorConvert.xyzD65ToOklch(x, y, z);
    }

    /** Returns CIE Lab D50 coordinates as [L, a, b]. */
    public double[] toLab() {
        return ColorConvert.xyzD65ToLab(x, y, z);
    }

    /** Returns CIE LCH D50 coordinates as [L, C, h], with hue in degrees. */
    public double[] toLch() {
        double[] lab = toLab();
        double chroma = Math.hypot(lab[1], lab[2]);
        double hue = chroma < 1e-12 ? 0 : Math.toDegrees(Math.atan2(lab[2], lab[1]));
        if (hue < 0) hue += 360;
        return new double[] { lab[0], chroma, hue };
    }

    /** Returns an approximate CMYK conversion from the clipped sRGB view. */
    public double[] toCmyk() {
        double[] encoded = toSrgb();
        return ColorConvert.rgbToCmyk(
            ColorConvert.clamp(encoded[0], 0, 1),
            ColorConvert.clamp(encoded[1], 0, 1),
            ColorConvert.clamp(encoded[2], 0, 1));
    }

    /** Converts this color to CMYK percentages using the supplied four-channel ICC profile. */
    public double[] toCmyk(ICC_Profile profile) {
        double[] normalized = toColorSpace(requireCmykColorSpace(profile));
        return new double[] {
            normalized[0] * 100,
            normalized[1] * 100,
            normalized[2] * 100,
            normalized[3] * 100
        };
    }

    /**
     * Composites this color over {@code background} in linear-light XYZ D65.
     * The result retains its resulting alpha; compositing over an opaque color
     * produces an opaque color suitable for terminal output.
     */
    public UColor compositeOn(UColor background) {
        Objects.requireNonNull(background, "background");
        double foregroundAlpha = alpha;
        double backgroundAlpha = background.alpha;
        double outputAlpha = foregroundAlpha + backgroundAlpha * (1 - foregroundAlpha);
        if (outputAlpha == 0) return new UColor(0, 0, 0, 0);

        double backgroundWeight = backgroundAlpha * (1 - foregroundAlpha);
        double outX = (x * foregroundAlpha + background.x * backgroundWeight) / outputAlpha;
        double outY = (y * foregroundAlpha + background.y * backgroundWeight) / outputAlpha;
        double outZ = (z * foregroundAlpha + background.z * backgroundWeight) / outputAlpha;
        return new UColor(outX, outY, outZ, outputAlpha);
    }

    /**
     * Mixes toward {@code other} by {@code amount} in [0, 1], interpolating in
     * OKLab with alpha-premultiplied weights.
     */
    public UColor mix(UColor other, double amount) {
        Objects.requireNonNull(other, "other");
        ColorConvert.requireFinite("Mix amount", amount);
        if (amount < 0 || amount > 1) {
            throw new IllegalArgumentException("Mix amount must be between 0 and 1");
        }
        if (amount == 0) return this;
        if (amount == 1) return other;

        double[] first = toOklab();
        double[] second = other.toOklab();
        double firstWeight = (1 - amount) * alpha;
        double secondWeight = amount * other.alpha;
        double outputAlpha = firstWeight + secondWeight;
        if (outputAlpha == 0) return new UColor(0, 0, 0, 0);

        double lightness = (first[0] * firstWeight + second[0] * secondWeight) / outputAlpha;
        double labA = (first[1] * firstWeight + second[1] * secondWeight) / outputAlpha;
        double labB = (first[2] * firstWeight + second[2] * secondWeight) / outputAlpha;
        return new UColor(ColorConvert.oklabToXyzD65(lightness, labA, labB), outputAlpha);
    }

    /** Raises OKLCH lightness by an amount in [0, 1], preserving chroma and hue. */
    public UColor lighten(double amount) {
        checkUnitAmount("Lighten amount", amount);
        double[] oklch = toOklch();
        double[] xyz = ColorConvert.oklchToXyzD65(Math.min(1, oklch[0] + amount), oklch[1], oklch[2]);
        return new UColor(xyz, alpha);
    }

    /** Lowers OKLCH lightness by an amount in [0, 1], preserving chroma and hue. */
    public UColor darken(double amount) {
        checkUnitAmount("Darken amount", amount);
        double[] oklch = toOklch();
        double[] xyz = ColorConvert.oklchToXyzD65(Math.max(0, oklch[0] - amount), oklch[1], oklch[2]);
        return new UColor(xyz, alpha);
    }

    /** Adds an absolute OKLCH chroma amount; negative values desaturate. */
    public UColor saturate(double amount) {
        ColorConvert.requireFinite("Saturation amount", amount);
        double[] oklch = toOklch();
        double[] xyz = ColorConvert.oklchToXyzD65(oklch[0], Math.max(0, oklch[1] + amount), oklch[2]);
        return new UColor(xyz, alpha);
    }

    /** WCAG relative luminance, defined only for opaque colors. */
    public double relativeLuminance() {
        requireOpaqueForContrast();
        double[] linear = ColorConvert.xyzD65ToLinearSrgb(x, y, z);
        double red = ColorConvert.snapUnit(linear[0]);
        double green = ColorConvert.snapUnit(linear[1]);
        double blue = ColorConvert.snapUnit(linear[2]);
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
    }

    /** WCAG 2.x contrast ratio against another opaque color. */
    public double contrastRatio(UColor other) {
        Objects.requireNonNull(other, "other");
        double first = relativeLuminance();
        double second = other.relativeLuminance();
        double lighter = Math.max(first, second);
        double darker = Math.min(first, second);
        return (lighter + 0.05) / (darker + 0.05);
    }

    /** Returns whichever of opaque black or white has the higher contrast on this color. */
    public UColor bestTextColor() {
        UColor black = UColor.rgb(0, 0, 0);
        UColor white = UColor.rgb(255, 255, 255);
        return contrastRatio(black) >= contrastRatio(white) ? black : white;
    }

    /** Creates an inclusive-endpoint OKLab gradient. A one-step gradient is {@code start}. */
    public static List<UColor> gradient(UColor start, UColor end, int steps) {
        Objects.requireNonNull(start, "start");
        Objects.requireNonNull(end, "end");
        if (steps < 1) throw new IllegalArgumentException("steps must be at least 1");
        if (steps == 1) return Collections.singletonList(start);
        List<UColor> colors = new ArrayList<>(steps);
        for (int i = 0; i < steps; i++) {
            colors.add(start.mix(end, i / (double) (steps - 1)));
        }
        return Collections.unmodifiableList(colors);
    }

    /** Creates an OKLCH rainbow palette without repeating the starting hue. */
    public static List<UColor> rainbow(int steps) {
        if (steps < 1) throw new IllegalArgumentException("steps must be at least 1");
        List<UColor> colors = new ArrayList<>(steps);
        for (int i = 0; i < steps; i++) {
            colors.add(UColor.oklch(0.72, 0.16, 360.0 * i / steps));
        }
        return Collections.unmodifiableList(colors);
    }

    // ── ANSI sequences ──

    public String fg() {
        ColorMode mode = effectiveMode();
        if (mode == ColorMode.NONE) return "";
        requireOpaqueForTerminal();
        switch (mode) {
            case COLORS_16: {
                int index = terminalPalette.nearest16(r, g, b);
                int code = index < 8 ? 30 + index : 90 + index - 8;
                return ESC + code + "m";
            }
            case COLORS_256:
                return ESC + "38;5;" + terminalPalette.nearest256(r, g, b) + "m";
            default:
                return fgSeq;
        }
    }

    public String bg() {
        ColorMode mode = effectiveMode();
        if (mode == ColorMode.NONE) return "";
        requireOpaqueForTerminal();
        switch (mode) {
            case COLORS_16: {
                int index = terminalPalette.nearest16(r, g, b);
                int code = index < 8 ? 40 + index : 100 + index - 8;
                return ESC + code + "m";
            }
            case COLORS_256:
                return ESC + "48;5;" + terminalPalette.nearest256(r, g, b) + "m";
            default:
                return bgSeq;
        }
    }

    public String wrap(String text) {
        if (effectiveMode() == ColorMode.NONE) return text;
        return fg() + text + RESET_SEQ;
    }

    public String wrapBg(String text) {
        if (effectiveMode() == ColorMode.NONE) return text;
        return bg() + text + RESET_SEQ;
    }

    // ── Styles ──

    public StyledColor bold() { return new StyledColor(this, null).bold(); }
    public StyledColor dim() { return new StyledColor(this, null).dim(); }
    public StyledColor italic() { return new StyledColor(this, null).italic(); }
    public StyledColor underline() { return new StyledColor(this, null).underline(); }
    public StyledColor blink() { return new StyledColor(this, null).blink(); }
    public StyledColor reverse() { return new StyledColor(this, null).reverse(); }
    public StyledColor strikethrough() { return new StyledColor(this, null).strikethrough(); }

    public StyledColor on(UColor background) {
        return new StyledColor(this, Objects.requireNonNull(background, "background"));
    }

    // ── Print ──

    public void print(String text) {
        System.out.print(wrap(text));
    }

    public void println(String text) {
        System.out.println(wrap(text));
    }

    public void printf(String fmt, Object... args) {
        String text = String.format(fmt, args);
        System.out.print(wrap(text));
    }

    public void printTo(PrintStream out, String text) {
        out.print(wrap(text));
    }

    // ── Terminal detection and utilities ──

    public static String reset() {
        return RESET_SEQ;
    }

    /** Strips ANSI CSI, OSC and other string-control sequences from text. */
    public static String strip(String text) {
        return TerminalText.strip(text);
    }

    /** Returns terminal-cell width, excluding ANSI controls; multi-line text uses its widest line. */
    public static int visibleLength(String text) {
        return TerminalText.visibleLength(text);
    }

    /** Escapes terminal control characters in untrusted text while preserving tabs and line breaks. */
    public static String escapeAnsi(String text) {
        return TerminalText.escapeControls(text);
    }

    /** Wraps text in an OSC 8 hyperlink when color/terminal output is enabled. */
    public static String link(String text, String url) {
        return TerminalText.link(text, url, effectiveMode() != ColorMode.NONE);
    }

    /** Sets the output mode. An explicit mode overrides environment detection. */
    public static void forceMode(ColorMode mode) {
        currentMode = Objects.requireNonNull(mode, "mode");
    }

    /** Sets a process-wide custom palette for ANSI 16- and 256-color quantization. */
    public static void setTerminalPalette(TerminalPalette palette) {
        terminalPalette = Objects.requireNonNull(palette, "palette");
    }

    /** Restores the standard xterm-compatible palette. */
    public static void resetTerminalPalette() {
        terminalPalette = TerminalPalette.standard();
    }

    /** Returns the currently configured immutable terminal palette. */
    public static TerminalPalette getTerminalPalette() {
        return terminalPalette;
    }

    /** True when the current effective mode will emit ANSI color sequences. */
    public static boolean isSupported() {
        return effectiveMode() != ColorMode.NONE;
    }

    /** True when the effective mode emits 24-bit truecolor. */
    public static boolean is24BitSupported() {
        return effectiveMode() == ColorMode.TRUE_COLOR;
    }

    static ColorMode effectiveMode() {
        ColorMode mode = currentMode;
        if (mode != ColorMode.AUTO) return mode;
        return detectMode(System.console() != null, System.getenv());
    }

    /** Package-visible for deterministic terminal-detection tests. */
    static ColorMode detectMode(boolean hasConsole, Map<String, String> environment) {
        Objects.requireNonNull(environment, "environment");

        String noColor = environment.get("NO_COLOR");
        if (noColor != null && !noColor.isEmpty()) return ColorMode.NONE;

        if (environment.containsKey("FORCE_COLOR")) {
            return forceColorMode(environment.get("FORCE_COLOR"));
        }

        if (!hasConsole) return ColorMode.NONE;
        String term = environment.get("TERM");
        if (term != null && "dumb".equalsIgnoreCase(term)) return ColorMode.NONE;

        String colorTerm = environment.get("COLORTERM");
        if (colorTerm != null) {
            String normalized = colorTerm.toLowerCase(Locale.ROOT);
            if ("truecolor".equals(normalized) || "24bit".equals(normalized)) {
                return ColorMode.TRUE_COLOR;
            }
        }
        if (term != null && term.toLowerCase(Locale.ROOT).contains("256color")) {
            return ColorMode.COLORS_256;
        }
        // When a TTY is available but it declares no richer capability, only
        // assume the portable ANSI 16-color set rather than guessing truecolor.
        return ColorMode.COLORS_16;
    }

    private static ColorMode forceColorMode(String value) {
        if (value == null) return ColorMode.TRUE_COLOR;
        switch (value.trim().toLowerCase(Locale.ROOT)) {
            case "0":
            case "false":
            case "off":
            case "none":
            case "never":
                return ColorMode.NONE;
            case "1":
                return ColorMode.COLORS_16;
            case "2":
                return ColorMode.COLORS_256;
            case "3":
                return ColorMode.TRUE_COLOR;
            default:
                // A non-standard but non-empty FORCE_COLOR value still means
                // the caller explicitly requested color; choose the richest mode.
                return ColorMode.TRUE_COLOR;
        }
    }

    // ── Internal helpers ──

    private static double[] normalizedCmyk(double c, double m, double y, double k) {
        ColorConvert.requireFinite("Cyan", c);
        ColorConvert.requireFinite("Magenta", m);
        ColorConvert.requireFinite("Yellow", y);
        ColorConvert.requireFinite("Key", k);
        return new double[] {
            ColorConvert.clamp(c, 0, 100) / 100.0,
            ColorConvert.clamp(m, 0, 100) / 100.0,
            ColorConvert.clamp(y, 0, 100) / 100.0,
            ColorConvert.clamp(k, 0, 100) / 100.0
        };
    }

    private static ICC_ColorSpace requireCmykColorSpace(ICC_Profile profile) {
        Objects.requireNonNull(profile, "profile");
        if (profile.getColorSpaceType() != ColorSpace.TYPE_CMYK) {
            throw new IllegalArgumentException("ICC profile must have four-component CMYK color space");
        }
        return new ICC_ColorSpace(profile);
    }

    private static float[] toFiniteFloatArray(double[] values, String label) {
        float[] result = new float[values.length];
        for (int i = 0; i < values.length; i++) {
            ColorConvert.requireFinite(label + " " + i, values[i]);
            result[i] = (float) values[i];
            if (!Float.isFinite(result[i])) {
                throw new IllegalArgumentException(label + " " + i + " is outside the JDK ColorSpace numeric range");
            }
        }
        return result;
    }

    private static void requireThreeFinite(float[] values, String operation) {
        if (values == null || values.length != 3) {
            throw new IllegalArgumentException(operation + " returned an invalid XYZ array");
        }
        for (int i = 0; i < values.length; i++) {
            if (!Float.isFinite(values[i])) {
                throw new IllegalArgumentException(operation + " returned non-finite XYZ");
            }
        }
    }

    private static void checkUnitAmount(String name, double amount) {
        ColorConvert.requireFinite(name, amount);
        if (amount < 0 || amount > 1) {
            throw new IllegalArgumentException(name + " must be between 0 and 1");
        }
    }

    private void requireOpaqueForTerminal() {
        if (alpha != 1.0) {
            throw new IllegalStateException(
                "ANSI terminals do not support alpha; composite this color over an opaque color first"
            );
        }
    }

    private void requireOpaqueForContrast() {
        if (alpha != 1.0) {
            throw new IllegalStateException(
                "WCAG contrast requires opaque colors; composite this color over an opaque color first"
            );
        }
    }

    boolean isOpaque() { return alpha == 1.0; }
    int getR() { return r; }
    int getG() { return g; }
    int getB() { return b; }
    int getA() { return a; }

    private static String buildFg(int r, int g, int b) {
        return ESC + "38;2;" + r + ";" + g + ";" + b + "m";
    }

    private static String buildBg(int r, int g, int b) {
        return ESC + "48;2;" + r + ";" + g + ";" + b + "m";
    }

    @Override
    public String toString() {
        if (isSrgbEquivalent()) {
            if (alpha == 1.0) return "UColor(r=" + r + ", g=" + g + ", b=" + b + ")";
            return "UColor(r=" + r + ", g=" + g + ", b=" + b + ", alpha=" + alpha + ")";
        }
        return "UColor(xyzD65=(" + x + ", " + y + ", " + z + "), rgba=("
            + r + ", " + g + ", " + b + "), alpha=" + alpha + ")";
    }

    private boolean isSrgbEquivalent() {
        double[] srgbXyz = ColorConvert.srgbToXyz(r, g, b);
        return Double.compare(x, srgbXyz[0]) == 0
            && Double.compare(y, srgbXyz[1]) == 0
            && Double.compare(z, srgbXyz[2]) == 0;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof UColor)) return false;
        UColor color = (UColor) o;
        return Double.compare(x, color.x) == 0
            && Double.compare(y, color.y) == 0
            && Double.compare(z, color.z) == 0
            && Double.compare(alpha, color.alpha) == 0;
    }

    @Override
    public int hashCode() {
        int result = Double.hashCode(x);
        result = 31 * result + Double.hashCode(y);
        result = 31 * result + Double.hashCode(z);
        return 31 * result + Double.hashCode(alpha);
    }
}
