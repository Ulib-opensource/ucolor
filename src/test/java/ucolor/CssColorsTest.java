package ucolor;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CssColorsTest {

    @BeforeEach
    void setup() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void colorCount() {
        assertEquals(148, CssColors.size());
    }

    @Test
    void red() {
        assertArrayEquals(new int[]{255, 0, 0}, UColor.css("red").toRgb());
    }

    @Test
    void blue() {
        assertArrayEquals(new int[]{0, 0, 255}, UColor.css("blue").toRgb());
    }

    @Test
    void lime() {
        assertArrayEquals(new int[]{0, 255, 0}, UColor.css("lime").toRgb());
    }

    @Test
    void coral() {
        assertArrayEquals(new int[]{255, 127, 80}, UColor.css("coral").toRgb());
    }

    @Test
    void rebeccapurple() {
        assertArrayEquals(new int[]{102, 51, 153}, UColor.css("rebeccapurple").toRgb());
    }

    @Test
    void black() {
        assertArrayEquals(new int[]{0, 0, 0}, UColor.css("black").toRgb());
    }

    @Test
    void white() {
        assertArrayEquals(new int[]{255, 255, 255}, UColor.css("white").toRgb());
    }

    @Test
    void midnightblue() {
        assertArrayEquals(new int[]{25, 25, 112}, UColor.css("midnightblue").toRgb());
    }

    @Test
    void gold() {
        assertArrayEquals(new int[]{255, 215, 0}, UColor.css("gold").toRgb());
    }

    @Test
    void teal() {
        assertArrayEquals(new int[]{0, 128, 128}, UColor.css("teal").toRgb());
    }

    @Test
    void caseInsensitive() {
        assertArrayEquals(UColor.css("coral").toRgb(), UColor.css("CORAL").toRgb());
        assertArrayEquals(UColor.css("coral").toRgb(), UColor.css("Coral").toRgb());
    }

    @Test
    void unknownColorThrows() {
        assertThrows(IllegalArgumentException.class, () -> UColor.css("blurple"));
    }

    @Test
    void unknownColorMessage() {
        IllegalArgumentException e = assertThrows(
            IllegalArgumentException.class, () -> UColor.css("pasunecouleur"));
        assertTrue(e.getMessage().contains("pasunecouleur"));
    }
}
