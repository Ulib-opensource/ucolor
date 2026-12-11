package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;

import static org.junit.jupiter.api.Assertions.*;

/** ANSI style composition, background blending and stream output contracts. */
class StyledColorContractTest {

    @BeforeEach
    void useTrueColor() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @AfterEach
    void restoreMode() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void eachTextStyleUsesItsStandardSgrCodeAndCanBeWrapped() {
        UColor color = UColor.rgb(12, 34, 56);
        String foreground = color.fg();
        String[][] cases = {
            {"1", "bold"},
            {"2", "dim"},
            {"3", "italic"},
            {"4", "underline"},
            {"5", "blink"},
            {"7", "reverse"},
            {"9", "strikethrough"}
        };
        for (String[] item : cases) {
            StyledColor style = styleFor(color, item[1]);
            String expectedPrefix = "\u001B[" + item[0] + "m" + foreground;
            assertEquals(expectedPrefix, style.fg(), item[1] + " prefix");
            assertEquals(expectedPrefix + "text\u001B[0m", style.wrap("text"), item[1] + " wrapping");
        }
    }

    @Test
    void styleChainsAreImmutableOrderedAndIdempotent() {
        UColor color = UColor.rgb(1, 2, 3);
        StyledColor bold = color.bold();
        StyledColor chain = bold.bold().italic().underline().strikethrough().italic();
        assertEquals("\u001B[1m" + color.fg(), bold.fg());
        assertEquals("\u001B[1m\u001B[3m\u001B[4m\u001B[9m" + color.fg(), chain.fg());
        assertEquals(chain.fg() + "x\u001B[0m", chain.wrap("x"));
        assertEquals("StyledColor(fg=" + color + ", bg=null, styles=[1, 3, 4, 9])", chain.toString());
    }

    @Test
    void explicitForegroundAndBackgroundComposeWithStylesInSequence() {
        UColor foreground = UColor.rgb(255, 0, 0);
        UColor background = UColor.rgb(0, 0, 255);
        StyledColor styled = foreground.bold().on(background).italic();
        String expectedPrefix = "\u001B[1m\u001B[3m" + foreground.fg() + background.bg();
        assertEquals(expectedPrefix, styled.fg());
        assertEquals(background.bg(), styled.bg());
        assertEquals(expectedPrefix + "content\u001B[0m", styled.wrap("content"));
        assertEquals(expectedPrefix + "content\u001B[0m", styled.wrapBg("content"));
        assertEquals("", foreground.bold().bg());
        assertThrows(NullPointerException.class, () -> foreground.on(null));
        assertEquals("", foreground.bold().on(null).bg());
    }

    @Test
    void translucentForegroundIsCompositedOnlyAgainstAnExplicitOpaqueBackground() {
        UColor foreground = UColor.rgba(255, 0, 0, 128);
        UColor white = UColor.rgb(255, 255, 255);
        assertThrows(IllegalStateException.class, () -> foreground.bold().fg());
        assertThrows(IllegalStateException.class, () -> foreground.italic().wrap("x"));
        String rendered = foreground.bold().on(white).wrap("x");
        assertTrue(rendered.contains("\u001B[38;2;255;187;187m"));
        assertTrue(rendered.contains(white.bg()));
        assertEquals("x", UColor.strip(rendered));

        assertThrows(IllegalStateException.class,
            () -> UColor.rgb(1, 2, 3).on(UColor.rgba(0, 0, 0, 128)).wrap("x"));
        UColor.forceMode(ColorMode.NONE);
        assertEquals("plain", foreground.bold().wrap("plain"));
        assertEquals("", foreground.bold().fg());
    }

    @Test
    void printHelpersWriteTheSameWrappedTextAndAlwaysRestoreTheOutputStream() throws Exception {
        UColor color = UColor.rgb(12, 34, 56);
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        try (PrintStream output = new PrintStream(buffer, true, StandardCharsets.UTF_8)) {
            color.printTo(output, "direct");
            color.bold().printTo(output, " styled");
        }
        assertEquals(color.wrap("direct") + color.bold().wrap(" styled"),
            buffer.toString(StandardCharsets.UTF_8));

        PrintStream original = System.out;
        ByteArrayOutputStream captured = new ByteArrayOutputStream();
        try (PrintStream output = new PrintStream(captured, true, StandardCharsets.UTF_8)) {
            System.setOut(output);
            color.print("P");
            color.println("L");
            color.printf("%s-%d", "F", 7);
            color.bold().println("S");
        } finally {
            System.setOut(original);
        }
        String line = System.lineSeparator();
        assertEquals(color.wrap("P") + color.wrap("L") + line + color.wrap("F-7")
                + color.bold().wrap("S") + line,
            captured.toString(StandardCharsets.UTF_8));
    }

    @Test
    void noneModeKeepsStyledAndBackgroundTextPlain() {
        UColor.forceMode(ColorMode.NONE);
        UColor color = UColor.rgb(10, 20, 30);
        assertEquals("plain", color.bold().wrap("plain"));
        assertEquals("plain", color.bold().on(UColor.rgb(30, 20, 10)).wrapBg("plain"));
        assertEquals("", color.bold().fg());
        assertEquals("", color.bold().on(UColor.rgb(1, 2, 3)).bg());
    }

    private static StyledColor styleFor(UColor color, String name) {
        switch (name) {
            case "bold": return color.bold();
            case "dim": return color.dim();
            case "italic": return color.italic();
            case "underline": return color.underline();
            case "blink": return color.blink();
            case "reverse": return color.reverse();
            case "strikethrough": return color.strikethrough();
            default: throw new IllegalArgumentException(name);
        }
    }
}
