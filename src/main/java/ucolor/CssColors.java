package ucolor;

import java.util.Collections;
import java.util.HashMap;
import java.util.Map;
import java.util.Locale;
import java.util.Objects;
import java.util.Set;

public final class CssColors {

    private CssColors() {}

    private static final Map<String, int[]> COLORS;

    static {
        Map<String, int[]> m = new HashMap<String, int[]>(200);
        // Reds
        m.put("indianred",            new int[]{205,92,92});
        m.put("lightcoral",           new int[]{240,128,128});
        m.put("salmon",               new int[]{250,128,114});
        m.put("darksalmon",           new int[]{233,150,122});
        m.put("lightsalmon",          new int[]{255,160,122});
        m.put("crimson",              new int[]{220,20,60});
        m.put("red",                  new int[]{255,0,0});
        m.put("firebrick",            new int[]{178,34,34});
        m.put("darkred",              new int[]{139,0,0});
        // Pinks
        m.put("pink",                 new int[]{255,192,203});
        m.put("lightpink",            new int[]{255,182,193});
        m.put("hotpink",              new int[]{255,105,180});
        m.put("deeppink",             new int[]{255,20,147});
        m.put("mediumvioletred",      new int[]{199,21,133});
        m.put("palevioletred",        new int[]{219,112,147});
        // Oranges
        m.put("coral",                new int[]{255,127,80});
        m.put("tomato",               new int[]{255,99,71});
        m.put("orangered",            new int[]{255,69,0});
        m.put("darkorange",           new int[]{255,140,0});
        m.put("orange",               new int[]{255,165,0});
        // Yellows
        m.put("gold",                 new int[]{255,215,0});
        m.put("yellow",               new int[]{255,255,0});
        m.put("lightyellow",          new int[]{255,255,224});
        m.put("lemonchiffon",         new int[]{255,250,205});
        m.put("lightgoldenrodyellow", new int[]{250,250,210});
        m.put("papayawhip",           new int[]{255,239,213});
        m.put("moccasin",             new int[]{255,228,181});
        m.put("peachpuff",            new int[]{255,218,185});
        m.put("palegoldenrod",        new int[]{238,232,170});
        m.put("khaki",                new int[]{240,230,140});
        m.put("darkkhaki",            new int[]{189,183,107});
        // Purples
        m.put("lavender",             new int[]{230,230,250});
        m.put("thistle",              new int[]{216,191,216});
        m.put("plum",                 new int[]{221,160,221});
        m.put("violet",               new int[]{238,130,238});
        m.put("orchid",               new int[]{218,112,214});
        m.put("fuchsia",              new int[]{255,0,255});
        m.put("magenta",              new int[]{255,0,255});
        m.put("mediumorchid",         new int[]{186,85,211});
        m.put("mediumpurple",         new int[]{147,112,219});
        m.put("rebeccapurple",        new int[]{102,51,153});
        m.put("blueviolet",           new int[]{138,43,226});
        m.put("darkviolet",           new int[]{148,0,211});
        m.put("darkorchid",           new int[]{153,50,204});
        m.put("darkmagenta",          new int[]{139,0,139});
        m.put("purple",               new int[]{128,0,128});
        m.put("indigo",               new int[]{75,0,130});
        m.put("slateblue",            new int[]{106,90,205});
        m.put("darkslateblue",        new int[]{72,61,139});
        m.put("mediumslateblue",      new int[]{123,104,238});
        // Greens
        m.put("greenyellow",          new int[]{173,255,47});
        m.put("chartreuse",           new int[]{127,255,0});
        m.put("lawngreen",            new int[]{124,252,0});
        m.put("lime",                 new int[]{0,255,0});
        m.put("limegreen",            new int[]{50,205,50});
        m.put("palegreen",            new int[]{152,251,152});
        m.put("lightgreen",           new int[]{144,238,144});
        m.put("mediumspringgreen",    new int[]{0,250,154});
        m.put("springgreen",          new int[]{0,255,127});
        m.put("mediumseagreen",       new int[]{60,179,113});
        m.put("seagreen",             new int[]{46,139,87});
        m.put("forestgreen",          new int[]{34,139,34});
        m.put("green",                new int[]{0,128,0});
        m.put("darkgreen",            new int[]{0,100,0});
        m.put("yellowgreen",          new int[]{154,205,50});
        m.put("olivedrab",            new int[]{107,142,35});
        m.put("olive",                new int[]{128,128,0});
        m.put("darkolivegreen",       new int[]{85,107,47});
        m.put("mediumaquamarine",     new int[]{102,205,170});
        m.put("darkseagreen",         new int[]{143,188,143});
        m.put("lightseagreen",        new int[]{32,178,170});
        m.put("darkcyan",             new int[]{0,139,139});
        m.put("teal",                 new int[]{0,128,128});
        // Blues
        m.put("aqua",                 new int[]{0,255,255});
        m.put("cyan",                 new int[]{0,255,255});
        m.put("lightcyan",            new int[]{224,255,255});
        m.put("paleturquoise",        new int[]{175,238,238});
        m.put("aquamarine",           new int[]{127,255,212});
        m.put("turquoise",            new int[]{64,224,208});
        m.put("mediumturquoise",      new int[]{72,209,204});
        m.put("darkturquoise",        new int[]{0,206,209});
        m.put("cadetblue",            new int[]{95,158,160});
        m.put("steelblue",            new int[]{70,130,180});
        m.put("lightsteelblue",       new int[]{176,196,222});
        m.put("powderblue",           new int[]{176,224,230});
        m.put("lightblue",            new int[]{173,216,230});
        m.put("skyblue",              new int[]{135,206,235});
        m.put("lightskyblue",         new int[]{135,206,250});
        m.put("deepskyblue",          new int[]{0,191,255});
        m.put("dodgerblue",           new int[]{30,144,255});
        m.put("cornflowerblue",       new int[]{100,149,237});
        m.put("royalblue",            new int[]{65,105,225});
        m.put("blue",                 new int[]{0,0,255});
        m.put("mediumblue",           new int[]{0,0,205});
        m.put("darkblue",             new int[]{0,0,139});
        m.put("navy",                 new int[]{0,0,128});
        m.put("midnightblue",         new int[]{25,25,112});
        // Browns
        m.put("cornsilk",             new int[]{255,248,220});
        m.put("blanchedalmond",       new int[]{255,235,205});
        m.put("bisque",               new int[]{255,228,196});
        m.put("navajowhite",          new int[]{255,222,173});
        m.put("wheat",                new int[]{245,222,179});
        m.put("burlywood",            new int[]{222,184,135});
        m.put("tan",                  new int[]{210,180,140});
        m.put("rosybrown",            new int[]{188,143,143});
        m.put("sandybrown",           new int[]{244,164,96});
        m.put("goldenrod",            new int[]{218,165,32});
        m.put("darkgoldenrod",        new int[]{184,134,11});
        m.put("peru",                 new int[]{205,133,63});
        m.put("chocolate",            new int[]{210,105,30});
        m.put("saddlebrown",          new int[]{139,69,19});
        m.put("sienna",               new int[]{160,82,45});
        m.put("brown",                new int[]{165,42,42});
        m.put("maroon",               new int[]{128,0,0});
        // Whites
        m.put("white",                new int[]{255,255,255});
        m.put("snow",                 new int[]{255,250,250});
        m.put("honeydew",             new int[]{240,255,240});
        m.put("mintcream",            new int[]{245,255,250});
        m.put("azure",                new int[]{240,255,255});
        m.put("aliceblue",            new int[]{240,248,255});
        m.put("ghostwhite",           new int[]{248,248,255});
        m.put("whitesmoke",           new int[]{245,245,245});
        m.put("seashell",             new int[]{255,245,238});
        m.put("beige",                new int[]{245,245,220});
        m.put("oldlace",              new int[]{253,245,230});
        m.put("floralwhite",          new int[]{255,250,240});
        m.put("ivory",                new int[]{255,255,240});
        m.put("antiquewhite",         new int[]{250,235,215});
        m.put("linen",                new int[]{250,240,230});
        m.put("lavenderblush",        new int[]{255,240,245});
        m.put("mistyrose",            new int[]{255,228,225});
        // Grays
        m.put("gainsboro",            new int[]{220,220,220});
        m.put("lightgray",            new int[]{211,211,211});
        m.put("lightgrey",            new int[]{211,211,211});
        m.put("silver",               new int[]{192,192,192});
        m.put("darkgray",             new int[]{169,169,169});
        m.put("darkgrey",             new int[]{169,169,169});
        m.put("gray",                 new int[]{128,128,128});
        m.put("grey",                 new int[]{128,128,128});
        m.put("dimgray",              new int[]{105,105,105});
        m.put("dimgrey",              new int[]{105,105,105});
        m.put("lightslategray",       new int[]{119,136,153});
        m.put("lightslategrey",       new int[]{119,136,153});
        m.put("slategray",            new int[]{112,128,144});
        m.put("slategrey",            new int[]{112,128,144});
        m.put("darkslategray",        new int[]{47,79,79});
        m.put("darkslategrey",        new int[]{47,79,79});
        m.put("black",                new int[]{0,0,0});

        COLORS = Collections.unmodifiableMap(m);
    }

    static int[] get(String name) {
        Objects.requireNonNull(name, "name");
        int[] rgb = COLORS.get(name.toLowerCase(Locale.ROOT));
        if (rgb == null) {
            throw new IllegalArgumentException("Unknown CSS color: " + name);
        }
        return rgb.clone();
    }

    /** Returns an immutable set of the supported CSS named-color keywords. */
    public static Set<String> names() {
        return COLORS.keySet();
    }

    /** Returns the number of CSS named-color keywords, including aliases. */
    public static int size() {
        return COLORS.size();
    }
}
