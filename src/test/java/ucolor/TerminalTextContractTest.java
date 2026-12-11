package ucolor;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Terminal-control stripping, safe text handling, hyperlink and Unicode cell-width tests. */
class TerminalTextContractTest {

    @BeforeEach
    void enableTerminalOutput() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @AfterEach
    void restoreTerminalOutput() {
        UColor.forceMode(ColorMode.TRUE_COLOR);
    }

    @Test
    void stripRemovesSevenBitAndEightBitEcma48SequenceFamilies() {
        assertEquals("plain", UColor.strip("\u001B[31mplain\u001B[0m"));
        assertEquals("plain", UColor.strip("\u009B31mplain\u009B0m"));
        assertEquals("text", UColor.strip("\u001B]0;title\u0007text"));
        assertEquals("text", UColor.strip("\u001B]8;;https://example.test\u001B\\text\u001B]8;;\u001B\\"));
        assertEquals("text", UColor.strip("\u009D0;title\u009Ctext"));
        assertEquals("text", UColor.strip("\u001BPdcs payload\u001B\\text"));
        assertEquals("text", UColor.strip("\u001BXsos payload\u001B\\text"));
        assertEquals("text", UColor.strip("\u001B^pm payload\u001B\\text"));
        assertEquals("text", UColor.strip("\u001B_apc payload\u001B\\text"));
        assertEquals("text", UColor.strip("\u0090dcs payload\u009Ctext"));
        assertEquals("text", UColor.strip("\u009Esos payload\u009Ctext"));
        assertEquals("text", UColor.strip("\u009Fapc payload\u009Ctext"));
        assertEquals("saved", UColor.strip("\u001B7saved\u001B8"));
        assertEquals("designation", UColor.strip("\u001B(Bdesignation"));
        assertNull(UColor.strip(null));
    }

    @Test
    void incompleteSequencesAndStandaloneControlsAreRemovedWithoutLeakingIntroducers() {
        assertEquals("visible", UColor.strip("visible\u001B"));
        assertEquals("visible", UColor.strip("visible\u001B[31"));
        assertEquals("visible", UColor.strip("visible\u009B31"));
        assertEquals("visible", UColor.strip("visible\u001B]unterminated OSC"));
        assertEquals("visible", UColor.strip("visible\u001BPlong DCS"));
        assertEquals("ABC\n\r\tDE", UColor.strip("A\u0000B\u007FC\n\r\tD\u0085E"));
        assertEquals("", UColor.strip("\u0000\u001B\u009C\u007F\u0080"));
    }

    @Test
    void visibleLengthMeasuresCellsForTabsLinesAndCommonUnicodeClusters() {
        assertEquals(0, UColor.visibleLength(""));
        assertEquals(5, UColor.visibleLength("hello"));
        assertEquals(9, UColor.visibleLength("\tX"));
        assertEquals(8, UColor.visibleLength("abcd\t"));
        assertEquals(8, UColor.visibleLength("1234567\t"));
        assertEquals(6, UColor.visibleLength("alpha\nlonger"));
        assertEquals(10, UColor.visibleLength("0123456789\n中"));
        assertEquals(1, UColor.visibleLength("e\u0301"));
        assertEquals(1, UColor.visibleLength("a\u20DD"));
        assertEquals(2, UColor.visibleLength("中"));
        assertEquals(4, UColor.visibleLength("漢字"));
        assertEquals(2, UColor.visibleLength("A\uFE0F"));
        assertEquals(2, UColor.visibleLength("❤️"));
        assertEquals(2, UColor.visibleLength("👍🏽"));
        assertEquals(2, UColor.visibleLength("👩‍💻"));
        assertEquals(2, UColor.visibleLength("👨‍👩‍👧‍👦"));
        assertEquals(2, UColor.visibleLength("🇫🇷"));
        assertEquals(4, UColor.visibleLength("🇦🇧🇨"));
        assertEquals(3, UColor.visibleLength("\u001B[31mred\u001B[0m"));
        assertThrows(NullPointerException.class, () -> UColor.visibleLength(null));
    }

    @Test
    void escapeAnsiTurnsUnsafeControlsIntoVisibleCharactersAndPreservesTabAndNewline() {
        assertEquals("A␀B␍C␛[31mD␡E�F�G",
            UColor.escapeAnsi("A\u0000B\rC\u001B[31mD\u007FE\u0080F\u009FG"));
        assertEquals("line\n\tindent", UColor.escapeAnsi("line\n\tindent"));
        assertThrows(NullPointerException.class, () -> UColor.escapeAnsi(null));
    }

    @Test
    void osc8LinksUseSafeTextValidateUrlsAndRespectNoColorMode() {
        String url = "https://example.test/path?q=a%20b";
        String linked = UColor.link("open\u001B[31m docs", url);
        assertEquals("\u001B]8;;" + url + "\u001B\\open␛[31m docs\u001B]8;;\u001B\\", linked);
        assertEquals("open␛[31m docs", UColor.strip(linked));
        assertEquals("open␛[31m docs", UColor.link("open\u001B[31m docs", url).replace(
            "\u001B]8;;" + url + "\u001B\\", "").replace("\u001B]8;;\u001B\\", ""));

        UColor.forceMode(ColorMode.NONE);
        assertEquals("open␛[31m docs", UColor.link("open\u001B[31m docs", url));
        for (String invalidUrl : new String[] {"https://x\n.example", "https://x\u007F.example", "https://x\u0085.example"}) {
            assertThrows(IllegalArgumentException.class, () -> UColor.link("text", invalidUrl));
        }
        assertThrows(NullPointerException.class, () -> UColor.link(null, url));
        assertThrows(NullPointerException.class, () -> UColor.link("text", null));
    }
}
