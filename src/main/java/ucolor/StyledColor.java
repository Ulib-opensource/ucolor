package ucolor;

import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;

public final class StyledColor {

    private static final String ESC = "\033[";
    private static final String RESET_SEQ = ESC + "0m";

    private final UColor fg;
    private final UColor background;
    private final List<Integer> styles;

    StyledColor(UColor fg, UColor background) {
        this.fg = fg;
        this.background = background;
        this.styles = new ArrayList<>();
    }

    private StyledColor(UColor fg, UColor background, List<Integer> styles) {
        this.fg = fg;
        this.background = background;
        this.styles = styles;
    }

    private StyledColor withStyle(int code) {
        List<Integer> newStyles = new ArrayList<>(styles);
        if (!newStyles.contains(code)) {
            newStyles.add(code);
        }
        return new StyledColor(fg, background, newStyles);
    }

    public StyledColor bold()          { return withStyle(1); }
    public StyledColor dim()           { return withStyle(2); }
    public StyledColor italic()        { return withStyle(3); }
    public StyledColor underline()     { return withStyle(4); }
    public StyledColor blink()         { return withStyle(5); }
    public StyledColor reverse()       { return withStyle(7); }
    public StyledColor strikethrough() { return withStyle(9); }

    public StyledColor on(UColor bg) {
        return new StyledColor(fg, bg, styles);
    }

    public String fg() {
        return buildPrefix();
    }

    public String bg() {
        if (background == null) return "";
        return background.bg();
    }

    public String wrap(String text) {
        if (UColor.effectiveMode() == ColorMode.NONE) return text;
        return buildPrefix() + text + RESET_SEQ;
    }

    public String wrapBg(String text) {
        if (UColor.effectiveMode() == ColorMode.NONE) return text;
        if (background != null) {
            return buildPrefix() + text + RESET_SEQ;
        }
        return fg.wrapBg(text);
    }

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

    private String buildPrefix() {
        if (UColor.effectiveMode() == ColorMode.NONE) return "";
        StringBuilder sb = new StringBuilder();
        for (int code : styles) {
            sb.append(ESC).append(code).append('m');
        }
        if (fg != null) {
            UColor renderedForeground = fg;
            if (!fg.isOpaque()) {
                if (background == null || !background.isOpaque()) {
                    throw new IllegalStateException(
                        "A translucent foreground needs an explicit opaque background for terminal output"
                    );
                }
                renderedForeground = fg.compositeOn(background);
            }
            sb.append(renderedForeground.fg());
        }
        if (background != null) sb.append(background.bg());
        return sb.toString();
    }

    @Override
    public String toString() {
        return "StyledColor(fg=" + fg + ", bg=" + background + ", styles=" + styles + ")";
    }
}
