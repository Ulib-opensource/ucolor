package ucolor;

final class ColorConvert {

    private ColorConvert() {}

    static int clamp(int v, int min, int max) {
        return v < min ? min : (v > max ? max : v);
    }

    // ── HSL → RGB ──

    static int[] hslToRgb(double h, double s, double l) {
        double sn = Math.max(0, Math.min(100, s)) / 100.0;
        double ln = Math.max(0, Math.min(100, l)) / 100.0;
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

        return new int[] {
            clamp((int) Math.round((rp + m) * 255), 0, 255),
            clamp((int) Math.round((gp + m) * 255), 0, 255),
            clamp((int) Math.round((bp + m) * 255), 0, 255)
        };
    }

    // ── RGB → HSL ──

    static double[] rgbToHsl(int r, int g, int b) {
        double rn = r / 255.0;
        double gn = g / 255.0;
        double bn = b / 255.0;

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

    // ── OKLCH → RGB ──

    static int[] oklchToRgb(double L, double C, double h) {
        double hrad = Math.toRadians(((h % 360) + 360) % 360);
        double a = C * Math.cos(hrad);
        double b = C * Math.sin(hrad);

        // OKLab → LMS (cube root)
        double lp = L + 0.3963377774 * a + 0.2158037573 * b;
        double mp = L - 0.1055613458 * a - 0.0638541728 * b;
        double sp = L - 0.0894841775 * a - 1.2914855480 * b;

        // Cube root → LMS
        double ll = lp * lp * lp;
        double mm = mp * mp * mp;
        double ss = sp * sp * sp;

        // LMS → Linear sRGB
        double rl =  4.0767416621 * ll - 3.3077115913 * mm + 0.2309699292 * ss;
        double gl = -1.2684380046 * ll + 2.6097574011 * mm - 0.3413193965 * ss;
        double bl = -0.0041960863 * ll - 0.7034186147 * mm + 1.7076147010 * ss;

        return new int[] {
            clamp((int) Math.round(gammaEncode(rl) * 255), 0, 255),
            clamp((int) Math.round(gammaEncode(gl) * 255), 0, 255),
            clamp((int) Math.round(gammaEncode(bl) * 255), 0, 255)
        };
    }

    // ── RGB → OKLCH ──

    static double[] rgbToOklch(int r, int g, int b) {
        double rn = gammaDecode(r / 255.0);
        double gn = gammaDecode(g / 255.0);
        double bn = gammaDecode(b / 255.0);

        // Linear sRGB → LMS
        double ll = 0.4122214708 * rn + 0.5363325363 * gn + 0.0514459929 * bn;
        double mm = 0.2119034982 * rn + 0.6806995451 * gn + 0.1073969566 * bn;
        double ss = 0.0883024619 * rn + 0.2817188376 * gn + 0.6299787005 * bn;

        // LMS → LMS cube root
        double lp = Math.cbrt(ll);
        double mp = Math.cbrt(mm);
        double sp = Math.cbrt(ss);

        // LMS cube root → OKLab
        double L = 0.2104542553 * lp + 0.7936177850 * mp - 0.0040720468 * sp;
        double a = 1.9779984951 * lp - 2.4285922050 * mp + 0.4505937099 * sp;
        double bv = 0.0259040371 * lp + 0.7827717662 * mp - 0.8086757660 * sp;

        // OKLab → OKLCH
        double C = Math.sqrt(a * a + bv * bv);
        double h = Math.toDegrees(Math.atan2(bv, a));
        if (h < 0) h += 360.0;

        return new double[] { L, C, h };
    }

    // ── Gamma ──

    private static double gammaEncode(double x) {
        if (x <= 0.0031308) return 12.92 * x;
        return 1.055 * Math.pow(x, 1.0 / 2.4) - 0.055;
    }

    private static double gammaDecode(double x) {
        if (x <= 0.04045) return x / 12.92;
        return Math.pow((x + 0.055) / 1.055, 2.4);
    }

    // ── RGB → 256 color index ──

    static int rgbTo256(int r, int g, int b) {
        int r6 = Math.round(r / 255.0f * 5);
        int g6 = Math.round(g / 255.0f * 5);
        int b6 = Math.round(b / 255.0f * 5);
        return 16 + 36 * r6 + 6 * g6 + b6;
    }

    // ── RGB → 16 color index ──

    static int rgbTo16(int r, int g, int b) {
        // Map to nearest ANSI 16 color
        int gray = (r + g + b) / 3;
        boolean bright = gray > 127;
        int base = 0;

        // Determine dominant color
        if (r > 128 && g < 128 && b < 128)      base = 1;  // red
        else if (r < 128 && g > 128 && b < 128)  base = 2;  // green
        else if (r > 128 && g > 128 && b < 128)  base = 3;  // yellow
        else if (r < 128 && g < 128 && b > 128)  base = 4;  // blue
        else if (r > 128 && g < 128 && b > 128)  base = 5;  // magenta
        else if (r < 128 && g > 128 && b > 128)  base = 6;  // cyan
        else if (r > 192 && g > 192 && b > 192)  base = 7;  // white
        else if (gray < 64)                       base = 0;  // black
        else                                      base = 7;  // default white/gray

        return bright ? base + 8 : base;
    }
}
