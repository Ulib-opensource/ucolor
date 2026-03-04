package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import java.io.ByteArrayOutputStream;
import java.io.PrintStream;
import static org.junit.jupiter.api.Assertions.*;

class StyleTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void boldContainsBoldCode() {
        String fg = UColor.rgb(255, 0, 0).bold().fg();
        assertTrue(fg.contains("\033[1m"), "Should contain bold code");
        assertTrue(fg.contains("\033[38;2;255;0;0m"), "Should contain fg color");
    }

    @Test
    void italicContainsItalicCode() {
        String fg = UColor.rgb(0, 255, 0).italic().fg();
        assertTrue(fg.contains("\033[3m"));
    }

    @Test
    void underlineContainsCode() {
        String fg = UColor.rgb(0, 0, 255).underline().fg();
        assertTrue(fg.contains("\033[4m"));
    }

    @Test
    void strikethroughContainsCode() {
        String fg = UColor.rgb(0, 0, 255).strikethrough().fg();
        assertTrue(fg.contains("\033[9m"));
    }

    @Test
    void dimContainsCode() {
        String fg = UColor.rgb(0, 0, 255).dim().fg();
        assertTrue(fg.contains("\033[2m"));
    }

    @Test
    void blinkContainsCode() {
        String fg = UColor.rgb(0, 0, 255).blink().fg();
        assertTrue(fg.contains("\033[5m"));
    }

    @Test
    void reverseContainsCode() {
        String fg = UColor.rgb(0, 0, 255).reverse().fg();
        assertTrue(fg.contains("\033[7m"));
    }

    @Test
    void chainingStyles() {
        String fg = UColor.rgb(255, 0, 0).bold().underline().fg();
        assertTrue(fg.contains("\033[1m"), "Should contain bold");
        assertTrue(fg.contains("\033[4m"), "Should contain underline");
        assertTrue(fg.contains("\033[38;2;255;0;0m"), "Should contain color");
    }

    @Test
    void wrapWithStyle() {
        String result = UColor.css("red").bold().wrap("ERREUR");
        assertTrue(result.contains("\033[1m"));
        assertTrue(result.contains("\033[38;2;255;0;0m"));
        assertTrue(result.endsWith("\033[0m"));
        assertTrue(result.contains("ERREUR"));
    }

    @Test
    void onBackground() {
        StyledColor styled = UColor.css("white").on(UColor.css("darkred"));
        String result = styled.wrap("X");
        assertTrue(result.contains("\033[38;2;255;255;255m"), "Should contain white fg");
        assertTrue(result.contains("\033[48;2;139;0;0m"), "Should contain darkred bg");
        assertTrue(result.endsWith("\033[0m"));
    }

    @Test
    void boldOnBackground() {
        String result = UColor.css("white").bold().on(UColor.css("darkred")).wrap("X");
        assertTrue(result.contains("\033[1m"));
        assertTrue(result.contains("\033[38;2;255;255;255m"));
        assertTrue(result.contains("\033[48;2;139;0;0m"));
    }

    @Test
    void modeNoneStyled() {
        UColor.forceMode(ColorMode.NONE);
        String result = UColor.css("red").bold().underline().wrap("Hello");
        assertEquals("Hello", result);
    }

    @Test
    void printToStream() {
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        PrintStream ps = new PrintStream(baos);
        UColor.rgb(255, 0, 0).printTo(ps, "test");
        String output = baos.toString();
        assertTrue(output.contains("test"));
    }

    @Test
    void styledPrintToStream() {
        ByteArrayOutputStream baos = new ByteArrayOutputStream();
        PrintStream ps = new PrintStream(baos);
        UColor.rgb(255, 0, 0).bold().printTo(ps, "test");
        String output = baos.toString();
        assertTrue(output.contains("test"));
    }
}
