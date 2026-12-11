package ucolor;

import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/** Contract tests for the supported static CSS Color 4 grammar and named-color table. */
class CssColorParserCoverageTest {

    // Independent expected keyword/value table: catches missing names as well as bad RGB data.
    private static final String CSS_COLOR_CATALOG = """
        aliceblue=F0F8FF
        antiquewhite=FAEBD7
        aqua=00FFFF
        aquamarine=7FFFD4
        azure=F0FFFF
        beige=F5F5DC
        bisque=FFE4C4
        black=000000
        blanchedalmond=FFEBCD
        blue=0000FF
        blueviolet=8A2BE2
        brown=A52A2A
        burlywood=DEB887
        cadetblue=5F9EA0
        chartreuse=7FFF00
        chocolate=D2691E
        coral=FF7F50
        cornflowerblue=6495ED
        cornsilk=FFF8DC
        crimson=DC143C
        cyan=00FFFF
        darkblue=00008B
        darkcyan=008B8B
        darkgoldenrod=B8860B
        darkgray=A9A9A9
        darkgreen=006400
        darkgrey=A9A9A9
        darkkhaki=BDB76B
        darkmagenta=8B008B
        darkolivegreen=556B2F
        darkorange=FF8C00
        darkorchid=9932CC
        darkred=8B0000
        darksalmon=E9967A
        darkseagreen=8FBC8F
        darkslateblue=483D8B
        darkslategray=2F4F4F
        darkslategrey=2F4F4F
        darkturquoise=00CED1
        darkviolet=9400D3
        deeppink=FF1493
        deepskyblue=00BFFF
        dimgray=696969
        dimgrey=696969
        dodgerblue=1E90FF
        firebrick=B22222
        floralwhite=FFFAF0
        forestgreen=228B22
        fuchsia=FF00FF
        gainsboro=DCDCDC
        ghostwhite=F8F8FF
        gold=FFD700
        goldenrod=DAA520
        gray=808080
        green=008000
        greenyellow=ADFF2F
        grey=808080
        honeydew=F0FFF0
        hotpink=FF69B4
        indianred=CD5C5C
        indigo=4B0082
        ivory=FFFFF0
        khaki=F0E68C
        lavender=E6E6FA
        lavenderblush=FFF0F5
        lawngreen=7CFC00
        lemonchiffon=FFFACD
        lightblue=ADD8E6
        lightcoral=F08080
        lightcyan=E0FFFF
        lightgoldenrodyellow=FAFAD2
        lightgray=D3D3D3
        lightgreen=90EE90
        lightgrey=D3D3D3
        lightpink=FFB6C1
        lightsalmon=FFA07A
        lightseagreen=20B2AA
        lightskyblue=87CEFA
        lightslategray=778899
        lightslategrey=778899
        lightsteelblue=B0C4DE
        lightyellow=FFFFE0
        lime=00FF00
        limegreen=32CD32
        linen=FAF0E6
        magenta=FF00FF
        maroon=800000
        mediumaquamarine=66CDAA
        mediumblue=0000CD
        mediumorchid=BA55D3
        mediumpurple=9370DB
        mediumseagreen=3CB371
        mediumslateblue=7B68EE
        mediumspringgreen=00FA9A
        mediumturquoise=48D1CC
        mediumvioletred=C71585
        midnightblue=191970
        mintcream=F5FFFA
        mistyrose=FFE4E1
        moccasin=FFE4B5
        navajowhite=FFDEAD
        navy=000080
        oldlace=FDF5E6
        olive=808000
        olivedrab=6B8E23
        orange=FFA500
        orangered=FF4500
        orchid=DA70D6
        palegoldenrod=EEE8AA
        palegreen=98FB98
        paleturquoise=AFEEEE
        palevioletred=DB7093
        papayawhip=FFEFD5
        peachpuff=FFDAB9
        peru=CD853F
        pink=FFC0CB
        plum=DDA0DD
        powderblue=B0E0E6
        purple=800080
        rebeccapurple=663399
        red=FF0000
        rosybrown=BC8F8F
        royalblue=4169E1
        saddlebrown=8B4513
        salmon=FA8072
        sandybrown=F4A460
        seagreen=2E8B57
        seashell=FFF5EE
        sienna=A0522D
        silver=C0C0C0
        skyblue=87CEEB
        slateblue=6A5ACD
        slategray=708090
        slategrey=708090
        snow=FFFAFA
        springgreen=00FF7F
        steelblue=4682B4
        tan=D2B48C
        teal=008080
        thistle=D8BFD8
        tomato=FF6347
        turquoise=40E0D0
        violet=EE82EE
        wheat=F5DEB3
        white=FFFFFF
        whitesmoke=F5F5F5
        yellow=FFFF00
        yellowgreen=9ACD32
        """;

    @Test
    void entireCssNamedColorCatalogMatchesTheStandardRgbValues() {
        Set<String> expectedNames = new HashSet<>();
        int count = 0;
        for (String row : CSS_COLOR_CATALOG.split("\\R")) {
            String[] nameAndHex = row.split("=");
            assertEquals(2, nameAndHex.length, "Malformed fixture row: " + row);
            String name = nameAndHex[0];
            assertTrue(expectedNames.add(name), "Duplicate fixture name: " + name);
            assertEquals("#" + nameAndHex[1], UColor.css(name).toHex(), name);
            assertEquals("#" + nameAndHex[1], UColor.css(name.toUpperCase(Locale.ROOT)).toHex(), name);
            count++;
        }
        assertEquals(148, count);
        assertEquals(148, CssColors.size());
        assertEquals(expectedNames, CssColors.names());
        assertThrows(UnsupportedOperationException.class, () -> CssColors.names().add("not-a-css-color"));
    }

    @Test
    void aliasesAndTransparentAreDistinctFromTheNamedColorCatalog() {
        assertEquals(UColor.css("aqua"), UColor.css("cyan"));
        assertEquals(UColor.css("fuchsia"), UColor.css("magenta"));
        assertEquals(UColor.css("gray"), UColor.css("grey"));
        assertEquals(UColor.css("darkgray"), UColor.css("darkgrey"));
        assertEquals(UColor.css("lightslategray"), UColor.css("lightslategrey"));
        assertFalse(CssColors.names().contains("transparent"));
        assertArrayEquals(new int[] {0, 0, 0, 0}, UColor.css("transparent").toRgba());
        assertEquals(0.0, UColor.css("transparent").alpha(), 0.0);
    }

    @Test
    void hexAndRgbSyntaxAcceptsCssFormsAndPreservesFractionalChannels() {
        assertEquals(UColor.hex("#abc"), UColor.css("  #abc  "));
        assertArrayEquals(new int[] {170, 187, 204, 255}, UColor.css("#abc").toRgba());
        assertArrayEquals(new int[] {170, 187, 204, 221}, UColor.css("#abcd").toRgba());
        assertArrayEquals(new int[] {170, 187, 204, 255}, UColor.css("#AABBCC").toRgba());
        assertArrayEquals(new int[] {170, 187, 204, 128}, UColor.css("#aabbcc80").toRgba());

        assertArrayEquals(new int[] {255, 0, 127, 128}, UColor.css("RGB(255 0 127.4 / 50%)").toRgba());
        assertArrayEquals(new int[] {0, 255, 0, 64}, UColor.css("rgba(0, 255, 0, 0.25)").toRgba());
        assertArrayEquals(new double[] {0.5, 0, 0.5}, UColor.css("rgb(50% 0% 50%)").toSrgb(), 1e-8);
        assertArrayEquals(new double[] {0.5, 10.25 / 255.0, 20.5 / 255.0},
            UColor.css("rgb(127.5 10.25 20.5 / 10%)").toSrgb(), 1e-9);
        assertEquals(0.1, UColor.css("rgb(127.5 10.25 20.5 / 10%)").alpha(), 1e-12);
        assertArrayEquals(new double[] {0, 0, 0}, UColor.css("rgb(none none none / none)").toSrgb(), 0.0);
    }

    @Test
    void rgbChannelsAndAlphaUseTheirSpecifiedClampingRules() {
        UColor belowAndAbove = UColor.css("rgb(-10 300 999 / 150%)");
        assertArrayEquals(new int[] {0, 255, 255, 255}, belowAndAbove.toRgba());
        assertArrayEquals(new int[] {1, 0, 0, 0}, UColor.css("rgb(1 0 0 / -20%)").toRgba());
        assertEquals(0.0, UColor.css("rgb(1 0 0 / -0.2)").alpha(), 0.0);
        assertEquals(1.0, UColor.css("rgb(1 0 0 / 1.2)").alpha(), 0.0);
    }

    @Test
    void hslAndHwbSupportAngleUnitsPercentagesAlphaAndBoundaryBehavior() {
        int[] cyan = UColor.css("hsl(180deg 100% 50%)").toRgb();
        assertArrayEquals(cyan, UColor.css("hsl(200grad 100% 50%)").toRgb());
        assertArrayEquals(cyan, UColor.css("hsl(3.141592653589793rad 100% 50%)").toRgb());
        assertArrayEquals(cyan, UColor.css("hsl(0.5turn 100% 50%)").toRgb());
        assertArrayEquals(UColor.css("hsl(0 100% 50%)").toRgb(), UColor.css("hsl(720 100% 50%)").toRgb());
        assertArrayEquals(new int[] {255, 0, 0, 128}, UColor.css("hsla(-360 100% 50% / 50%)").toRgba());
        assertArrayEquals(new int[] {255, 255, 255}, UColor.css("hsl(0 100% 150%)").toRgb());
        assertArrayEquals(new int[] {0, 0, 0}, UColor.css("hsl(0 100% -50%)").toRgb());

        assertArrayEquals(new int[] {255, 0, 0}, UColor.css("hwb(0 0% 0%)").toRgb());
        assertArrayEquals(new int[] {255, 255, 255}, UColor.css("hwb(0 100% 0%)").toRgb());
        assertArrayEquals(new double[] {0.8, 0.2, 0.2}, UColor.css("hwb(0 20% 20%)").toSrgb(), 1e-8);
        assertArrayEquals(new double[] {0.2, 0.2, 0.2}, UColor.css("hwb(120 20% 80%)").toSrgb(), 1e-8);
        assertArrayEquals(new double[] {0.4, 0.4, 0.4}, UColor.css("hwb(120 40% 60%)").toSrgb(), 1e-8);
        assertEquals(0.25, UColor.css("hwb(120 0% 0% / 25%)").alpha(), 0.0);
    }

    @Test
    void labLchOklabAndOklchPreserveTheirNativeCoordinates() {
        assertArrayEquals(new double[] {50, 0, 0}, UColor.css("lab(50 0 0)").toLab(), 1e-4);
        assertArrayEquals(new double[] {50, 20, 180}, UColor.css("lch(50 20 180deg)").toLch(), 1e-3);
        assertArrayEquals(new double[] {0.5, 0, 0}, UColor.css("oklab(50% 0 0)").toOklab(), 2e-6);
        assertArrayEquals(new double[] {0.5, 0.04, -0.04}, UColor.css("oklab(50% 10% -10%)").toOklab(), 2e-6);
        assertArrayEquals(new double[] {0.7, 0.1, 40}, UColor.css("oklch(70% 0.1 40)").toOklch(), 2e-5);
        assertArrayEquals(new double[] {0.7, 0.1, 40}, UColor.css("oklch(70% 25% 44.44444444444444grad)").toOklch(), 2e-5);
        assertEquals(0.5, UColor.css("lab(50 0 0 / 50%)").alpha(), 0.0);
        assertEquals(0.25, UColor.css("lch(50 20 180 / 0.25)").alpha(), 0.0);
    }

    @Test
    void colorFunctionCoversEverySupportedProfileAndAlphaNotation() {
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(srgb 0.2 0.3 0.4)").toSrgb(), 2e-6);
        assertArrayEquals(new double[] {0.5, 0.25, 0.125},
            UColor.css("color(srgb-linear 0.5 0.25 0.125)").toLinearSrgb(), 2e-6);
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(display-p3 0.2 0.3 0.4)").toDisplayP3(), 2e-6);
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(a98-rgb 0.2 0.3 0.4)").toA98Rgb(), 2e-5);
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(rec2020 0.2 0.3 0.4)").toRec2020(), 2e-5);
        assertArrayEquals(new double[] {0.2, 0.3, 0.4},
            UColor.css("color(prophoto-rgb 0.2 0.3 0.4)").toProPhotoRgb(), 2e-5);
        assertArrayEquals(new double[] {0.25, 0.5, 0.75},
            UColor.css("color(xyz 0.25 0.5 0.75)").toXyzD65(), 0.0);
        assertArrayEquals(new double[] {0.25, 0.5, 0.75},
            UColor.css("color(xyz-d65 0.25 0.5 0.75 / 25%)").toXyzD65(), 0.0);
        assertArrayEquals(new double[] {0.25, 0.5, 0.75},
            UColor.css("color(xyz-d50 0.25 0.5 0.75)").toXyzD50(), 2e-6);
        assertArrayEquals(new double[] {1, 0, 0},
            UColor.css("color(display-p3 100% 0% 0% / 0.5)").toDisplayP3(), 2e-6);
        assertEquals(0.5, UColor.css("color(display-p3 1 0 0 / 50%)").alpha(), 0.0);
        assertEquals(0.5, UColor.css("color(display-p3 1 0 0 0.5)").alpha(), 0.0);
    }

    @Test
    void malformedAndUnsupportedCssInputsFailExplicitly() {
        assertThrows(NullPointerException.class, () -> UColor.css(null));
        assertThrows(IllegalArgumentException.class, () -> UColor.css(""));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("   "));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("notacolor"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("currentColor"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("#12"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("#ggg"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("#12345"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 2)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 2 3 4 5)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 2 3 / 0.2 / 0.3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 2 3 /)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 2 3 / 0.2 0.3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 two 3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 NaN 3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("rgb(1 Infinity 3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("hsl(20% 50% 50%)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("hsl(10gradx 50% 50%)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("hwb(1 2%)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("lab(50 0)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("lch(50 -1 20)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("oklch(0.5 -0.1 20)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("color(unknown-space 0 0 0)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("color(display-p3 0 0)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("color(display-p3 0 0 0 / 0.2 / 0.3)"));
        assertThrows(IllegalArgumentException.class, () -> UColor.css("unsupported(1 2 3)"));
    }
}
