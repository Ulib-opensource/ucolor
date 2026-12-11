package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class UColorTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    // ── Factory: rgb ──

    @Test
    void rgbBasic() {
        UColor c = UColor.rgb(255, 100, 50);
        assertArrayEquals(new int[]{255, 100, 50}, c.toRgb());
    }

    @Test
    void rgbClamping() {
        UColor c = UColor.rgb(300, -10, 50);
        assertArrayEquals(new int[]{255, 0, 50}, c.toRgb());
    }

    // ── Factory: hex ──

    @Test
    void hexFull() {
        UColor c = UColor.hex("#FF6432");
        assertArrayEquals(new int[]{255, 100, 50}, c.toRgb());
    }

    @Test
    void hexNoHash() {
        UColor c = UColor.hex("FF6432");
        assertArrayEquals(new int[]{255, 100, 50}, c.toRgb());
    }

    @Test
    void hexShorthand() {
        UColor c = UColor.hex("#F00");
        assertArrayEquals(new int[]{255, 0, 0}, c.toRgb());
    }

    @Test
    void hexShorthandNoHash() {
        UColor c = UColor.hex("F00");
        assertArrayEquals(new int[]{255, 0, 0}, c.toRgb());
    }

    @Test
    void hexCaseInsensitive() {
        UColor c = UColor.hex("ff6432");
        assertArrayEquals(new int[]{255, 100, 50}, c.toRgb());
    }

    @Test
    void hexInvalidChars() {
        assertThrows(IllegalArgumentException.class, () -> UColor.hex("GGG"));
    }

    @Test
    void hexInvalidLength() {
        assertThrows(IllegalArgumentException.class, () -> UColor.hex("#12345"));
    }

    @Test
    void hexBlackShort() {
        UColor c = UColor.hex("#000");
        assertArrayEquals(new int[]{0, 0, 0}, c.toRgb());
    }

    @Test
    void hexWhiteShort() {
        UColor c = UColor.hex("fff");
        assertArrayEquals(new int[]{255, 255, 255}, c.toRgb());
    }

    // ── ANSI sequences ──

    @Test
    void fgSequence() {
        assertEquals("\033[38;2;255;0;0m", UColor.rgb(255, 0, 0).fg());
    }

    @Test
    void bgSequence() {
        assertEquals("\033[48;2;255;0;0m", UColor.rgb(255, 0, 0).bg());
    }

    @Test
    void wrapSequence() {
        String result = UColor.rgb(255, 0, 0).wrap("X");
        assertEquals("\033[38;2;255;0;0mX\033[0m", result);
    }

    @Test
    void wrapBgSequence() {
        String result = UColor.rgb(255, 0, 0).wrapBg("X");
        assertEquals("\033[48;2;255;0;0mX\033[0m", result);
    }

    @Test
    void reset() {
        assertEquals("\033[0m", UColor.reset());
    }

    // ── Strip ──

    @Test
    void stripAnsi() {
        assertEquals("Hello", UColor.strip("\033[31mHello\033[0m"));
    }

    @Test
    void stripNull() {
        assertNull(UColor.strip(null));
    }

    @Test
    void stripNoAnsi() {
        assertEquals("Hello", UColor.strip("Hello"));
    }

    // ── Mode NONE ──

    @Test
    void modeNoneProducesPlainText() {
        UColor.forceMode(ColorMode.NONE);
        UColor c = UColor.rgb(255, 0, 0);
        assertEquals("", c.fg());
        assertEquals("", c.bg());
        assertEquals("Hello", c.wrap("Hello"));
    }

    // ── toString / equals / hashCode ──

    @Test
    void toStringFormat() {
        assertEquals("UColor(r=255, g=100, b=50)", UColor.rgb(255, 100, 50).toString());
    }

    @Test
    void equalsAndHashCode() {
        UColor a = UColor.rgb(255, 100, 50);
        UColor b = UColor.hex("#FF6432");
        assertEquals(a, b);
        assertEquals(a.hashCode(), b.hashCode());
    }

    // ── Conversion toHex ──

    @Test
    void toHex() {
        assertEquals("#FF6432", UColor.rgb(255, 100, 50).toHex());
    }
}
