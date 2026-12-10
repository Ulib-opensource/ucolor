package ucolor;

import java.util.Locale;
import java.util.Objects;

/** Parser for absolute CSS Color 4 values supported by UColor. */
final class CssColorParser {

    private CssColorParser() {}

    static UColor parse(String input) {
        Objects.requireNonNull(input, "color");
        String value = input.trim();
        if (value.isEmpty()) throw new IllegalArgumentException("CSS color cannot be empty");
        if (value.charAt(0) == '#') return UColor.hex(value);

        int open = value.indexOf('(');
        if (open > 0 && value.endsWith(")")) {
            String function = value.substring(0, open).trim().toLowerCase(Locale.ROOT);
            String body = value.substring(open + 1, value.length() - 1).trim();
            switch (function) {
                case "rgb":
                case "rgba":
                    return parseRgb(body);
                case "hsl":
                case "hsla":
                    return parseHsl(body);
                case "hwb":
                    return parseHwb(body);
                case "lab":
                    return parseLab(body);
                case "lch":
                    return parseLch(body);
                case "oklab":
                    return parseOklab(body);
                case "oklch":
                    return parseOklch(body);
                case "color":
                    return parseColorFunction(body);
                default:
                    throw new IllegalArgumentException("Unsupported CSS color function: " + function);
            }
        }

        String normalized = value.toLowerCase(Locale.ROOT);
        if ("transparent".equals(normalized)) return UColor.rgba(0, 0, 0, 0);
        int[] rgb = CssColors.get(normalized);
        return UColor.rgb(rgb[0], rgb[1], rgb[2]);
    }

    private static UColor parseRgb(String body) {
        Arguments args = arguments(body, 3);
        double r = rgbChannel(parseNumber(args.channels[0]));
        double g = rgbChannel(parseNumber(args.channels[1]));
        double b = rgbChannel(parseNumber(args.channels[2]));
        return UColor.srgb(r, g, b, alpha(args.alpha));
    }

    private static UColor parseHsl(String body) {
        Arguments args = arguments(body, 3);
        double hue = parseAngle(args.channels[0]);
        double saturation = parseNumber(args.channels[1]).value;
        double lightness = parseNumber(args.channels[2]).value;
        double[] rgb = ColorConvert.hslToSrgb(hue, saturation, lightness);
        return UColor.srgb(rgb[0], rgb[1], rgb[2], alpha(args.alpha));
    }

    private static UColor parseHwb(String body) {
        Arguments args = arguments(body, 3);
        double hue = parseAngle(args.channels[0]);
        double white = clampPercent(parseNumber(args.channels[1]));
        double black = clampPercent(parseNumber(args.channels[2]));
        double total = white + black;
        if (total >= 1) {
            double gray = white / total;
            return UColor.srgb(gray, gray, gray, alpha(args.alpha));
        }
        double[] pure = ColorConvert.hslToSrgb(hue, 100, 50);
        double scale = 1 - total;
        return UColor.srgb(
            pure[0] * scale + white,
            pure[1] * scale + white,
            pure[2] * scale + white,
            alpha(args.alpha));
    }

    private static UColor parseOklab(String body) {
        Arguments args = arguments(body, 3);
        double lightness = normalizedLightness(parseNumber(args.channels[0]));
        double a = okAxis(parseNumber(args.channels[1]));
        double b = okAxis(parseNumber(args.channels[2]));
        double[] xyz = ColorConvert.oklabToXyzD65(lightness, a, b);
        return UColor.fromXyzD65(xyz[0], xyz[1], xyz[2], alpha(args.alpha));
    }

    private static UColor parseOklch(String body) {
        Arguments args = arguments(body, 3);
        double lightness = normalizedLightness(parseNumber(args.channels[0]));
        CssNumber chromaValue = parseNumber(args.channels[1]);
        double chroma = chromaValue.percent ? chromaValue.value * 0.004 : chromaValue.value;
        double hue = parseAngle(args.channels[2]);
        double[] xyz = ColorConvert.oklchToXyzD65(lightness, chroma, hue);
        return UColor.fromXyzD65(xyz[0], xyz[1], xyz[2], alpha(args.alpha));
    }

    private static UColor parseLab(String body) {
        Arguments args = arguments(body, 3);
        double lightness = parseNumber(args.channels[0]).value;
        CssNumber aValue = parseNumber(args.channels[1]);
        CssNumber bValue = parseNumber(args.channels[2]);
        double a = aValue.percent ? aValue.value * 1.25 : aValue.value;
        double b = bValue.percent ? bValue.value * 1.25 : bValue.value;
        double[] xyz = ColorConvert.labToXyzD65(lightness, a, b);
        return UColor.fromXyzD65(xyz[0], xyz[1], xyz[2], alpha(args.alpha));
    }

    private static UColor parseLch(String body) {
        Arguments args = arguments(body, 3);
        double lightness = parseNumber(args.channels[0]).value;
        CssNumber chromaValue = parseNumber(args.channels[1]);
        double chroma = chromaValue.percent ? chromaValue.value * 1.5 : chromaValue.value;
        double hue = parseAngle(args.channels[2]);
        double[] xyz = ColorConvert.lchToXyzD65(lightness, chroma, hue);
        return UColor.fromXyzD65(xyz[0], xyz[1], xyz[2], alpha(args.alpha));
    }

    private static UColor parseColorFunction(String body) {
        ArgumentsWithProfile parsed = profileArguments(body);
        CssNumber rValue = parseNumber(parsed.channels[0]);
        CssNumber gValue = parseNumber(parsed.channels[1]);
        CssNumber bValue = parseNumber(parsed.channels[2]);
        double r = normalizedChannel(rValue);
        double g = normalizedChannel(gValue);
        double b = normalizedChannel(bValue);
        double[] xyz;

        switch (parsed.profile) {
            case "srgb":
                xyz = ColorConvert.linearSrgbToXyz(
                    ColorConvert.gammaDecode(r), ColorConvert.gammaDecode(g), ColorConvert.gammaDecode(b));
                break;
            case "srgb-linear":
                xyz = ColorConvert.linearSrgbToXyz(r, g, b);
                break;
            case "display-p3":
                xyz = ColorConvert.displayP3ToXyz(r, g, b);
                break;
            case "a98-rgb":
                xyz = ColorConvert.a98RgbToXyzD65(r, g, b);
                break;
            case "rec2020":
                xyz = ColorConvert.rec2020RgbToXyzD65(r, g, b);
                break;
            case "prophoto-rgb":
                xyz = ColorConvert.proPhotoRgbToXyzD65(r, g, b);
                break;
            case "xyz":
            case "xyz-d65":
                xyz = new double[] { r, g, b };
                break;
            case "xyz-d50":
                xyz = ColorConvert.xyzD50ToD65(r, g, b);
                break;
            default:
                throw new IllegalArgumentException("Unsupported CSS color() profile: " + parsed.profile);
        }
        return UColor.fromXyzD65(xyz[0], xyz[1], xyz[2], alpha(parsed.alpha));
    }

    private static Arguments arguments(String body, int channelCount) {
        String[] slash = body.split("/", -1);
        if (slash.length > 2) throw new IllegalArgumentException("CSS color has more than one alpha separator");
        String[] channels = tokens(slash[0]);
        String alpha = slash.length == 2 ? singleToken(slash[1], "alpha") : null;
        if (alpha == null && channels.length == channelCount + 1) {
            alpha = channels[channelCount];
            channels = slice(channels, channelCount);
        }
        if (channels.length != channelCount) {
            throw new IllegalArgumentException("Expected " + channelCount + " CSS color channels");
        }
        return new Arguments(channels, alpha);
    }

    private static ArgumentsWithProfile profileArguments(String body) {
        String[] slash = body.split("/", -1);
        if (slash.length > 2) throw new IllegalArgumentException("CSS color has more than one alpha separator");
        String[] values = tokens(slash[0]);
        if (values.length < 1) throw new IllegalArgumentException("CSS color() requires a profile name");
        String profile = values[0].toLowerCase(Locale.ROOT);
        String[] channels = new String[values.length - 1];
        System.arraycopy(values, 1, channels, 0, channels.length);
        String alpha = slash.length == 2 ? singleToken(slash[1], "alpha") : null;
        if (alpha == null && channels.length == 4) {
            alpha = channels[3];
            channels = slice(channels, 3);
        }
        if (channels.length != 3) {
            throw new IllegalArgumentException("color() requires a profile and three channels");
        }
        return new ArgumentsWithProfile(profile, channels, alpha);
    }

    private static String[] tokens(String value) {
        String trimmed = value.trim();
        return trimmed.isEmpty() ? new String[0] : trimmed.split("[,\\s]+");
    }

    private static String singleToken(String value, String name) {
        String[] tokens = tokens(value);
        if (tokens.length != 1) throw new IllegalArgumentException("Expected one " + name + " value");
        return tokens[0];
    }

    private static String[] slice(String[] values, int length) {
        String[] result = new String[length];
        System.arraycopy(values, 0, result, 0, length);
        return result;
    }

    private static CssNumber parseNumber(String token) {
        String value = token.trim().toLowerCase(Locale.ROOT);
        if ("none".equals(value)) return new CssNumber(0, false);
        boolean percent = value.endsWith("%");
        String number = percent ? value.substring(0, value.length() - 1) : value;
        try {
            double parsed = Double.parseDouble(number);
            ColorConvert.requireFinite("CSS color channel", parsed);
            return new CssNumber(parsed, percent);
        } catch (NumberFormatException exception) {
            throw new IllegalArgumentException("Invalid CSS color number: " + token, exception);
        }
    }

    private static double parseAngle(String token) {
        String value = token.trim().toLowerCase(Locale.ROOT);
        if (value.endsWith("deg")) return parseNumeric(value.substring(0, value.length() - 3));
        if (value.endsWith("grad")) return parseNumeric(value.substring(0, value.length() - 4)) * 0.9;
        if (value.endsWith("rad")) return Math.toDegrees(parseNumeric(value.substring(0, value.length() - 3)));
        if (value.endsWith("turn")) return parseNumeric(value.substring(0, value.length() - 4)) * 360;
        CssNumber angle = parseNumber(value);
        if (angle.percent) throw new IllegalArgumentException("Hue angles cannot be percentages");
        return angle.value;
    }

    private static double parseNumeric(String value) {
        try {
            double parsed = Double.parseDouble(value.trim());
            ColorConvert.requireFinite("CSS angle", parsed);
            return parsed;
        } catch (NumberFormatException exception) {
            throw new IllegalArgumentException("Invalid CSS angle: " + value, exception);
        }
    }

    private static double normalizedLightness(CssNumber value) {
        return value.percent ? value.value / 100.0 : value.value;
    }

    private static double okAxis(CssNumber value) {
        return value.percent ? value.value * 0.004 : value.value;
    }

    private static double normalizedChannel(CssNumber value) {
        return value.percent ? value.value / 100.0 : value.value;
    }

    private static double rgbChannel(CssNumber value) {
        double normalized = value.percent ? value.value / 100.0 : value.value / 255.0;
        return ColorConvert.clamp(normalized, 0, 1);
    }

    private static double clampPercent(CssNumber value) {
        return ColorConvert.clamp(value.value / 100.0, 0, 1);
    }

    private static double alpha(String token) {
        if (token == null) return 1;
        CssNumber value = parseNumber(token);
        return ColorConvert.clamp(value.percent ? value.value / 100.0 : value.value, 0, 1);
    }

    private static final class CssNumber {
        final double value;
        final boolean percent;

        CssNumber(double value, boolean percent) {
            this.value = value;
            this.percent = percent;
        }
    }

    private static final class Arguments {
        final String[] channels;
        final String alpha;

        Arguments(String[] channels, String alpha) {
            this.channels = channels;
            this.alpha = alpha;
        }
    }

    private static final class ArgumentsWithProfile {
        final String profile;
        final String[] channels;
        final String alpha;

        ArgumentsWithProfile(String profile, String[] channels, String alpha) {
            this.profile = profile;
            this.channels = channels;
            this.alpha = alpha;
        }
    }
}
