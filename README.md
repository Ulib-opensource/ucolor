# UColor

Cross-language libraries for color conversion and terminal styling. This repository currently contains:

- **Java** — the primary implementation and reference API documented below. There are no third-party runtime dependencies. Its ICC/`ColorSpace` integration uses the standard JDK `java.desktop` module; include it in custom `jlink` runtime images.
- **Python** — an API-aligned implementation in [`python/`](python/), with snake_case aliases, modern CSS parsing, optional Pillow/LittleCMS ICC support, and its own tests. See the [Python README](python/README.md) for its API and usage.
- **C11** — a portable implementation in [`c/`](c/) with a strict standalone parity harness.
- **C++17** — an idiomatic value-oriented API in [`cpp/`](cpp/) that bundles the shared C11 engine. See the [C++ README](cpp/README.md) for build and usage.
- **PHP 8.1+** — an API-aligned implementation in [`php/`](php/) with CSS parsing, color-space adapters, terminal palettes and text helpers. See the [PHP README](php/README.md) for installation and usage.

Run the C and C++ tests from their subproject directories with `make test`. Run PHP lint and parity checks from `php/` with `make check` (or just the contract suite with `composer test`); run Python tests from its subproject directory with:

```bash
cd python
python -m pip install -e '.[dev]'
python -m pytest tests/ -q
```

Add the optional `icc` extra (`python -m pip install -e '.[dev,icc]'`) to exercise ICC profile conversion; see `python/README.md` for details.

## Color representation and inputs

Colors are retained as XYZ D65 doubles plus normalized double-precision alpha. Wide-gamut and extended-range values are not reduced to sRGB on construction. Integer `toRgb()`, `toRgba()`, `toHex()` and terminal methods are clipped, 8-bit sRGB convenience views; use `toSrgb()`, `toLinearSrgb()` and `alpha()` for full-precision channels. ANSI terminal output is inherently limited to sRGB-like 8-bit values and cannot encode alpha.

| Input | Example | Notes |
|---|---|---|
| 8-bit sRGB / RGBA | `UColor.rgb(255, 100, 50)` / `UColor.rgba(255, 100, 50, 128)` | Integer channels, clamped to 0–255 |
| Extended sRGB | `UColor.srgb(1.1, -0.02, 0.5)` / `UColor.linearSrgb(0.2, 0.1, 0.8)` | Encoded and linear channels; extended values are preserved |
| Hex | `UColor.hex("#FF6432")` | `#RGB`, `#RGBA`, `#RRGGBB`, `#RRGGBBAA` |
| HSL / HWB | `UColor.hsl(200, 80, 50)` / `UColor.hwb(200, 10, 20)` | Hue in degrees; S/L/W/B in percent |
| OKLab / OKLCH | `UColor.oklab(0.7, 0.1, -0.1)` / `UColor.oklch(0.7, 0.15, 150)` | Preserved in XYZ; OKLCH hue in degrees |
| CIE Lab / LCH / XYZ | `UColor.lab(55, 25, -30)` / `UColor.xyzD50(0.2, 0.3, 0.1)` | D50 Lab/LCH and D50/D65 XYZ |
| Wide-gamut RGB | `displayP3`, `a98Rgb`, `rec2020`, `proPhotoRgb` | Encoded coordinates including extended-range values |
| CMYK | `UColor.cmyk(0, 60, 100, 0)` | Generic preview conversion, or supply an ICC profile |
| CSS | `UColor.css("coral")` / `UColor.css("oklch(70% 0.15 150)")` | Named colors, hex and static CSS Color 4 functions |

`UColor.css(...)` accepts the 148 CSS named colors, `transparent`, hex forms, `rgb[a]()`, `hsl[a]()`, `hwb()`, `lab()`, `lch()`, `oklab()`, `oklch()` and `color()` with `srgb`, `srgb-linear`, `display-p3`, `a98-rgb`, `rec2020`, `prophoto-rgb`, `xyz`, `xyz-d65` and `xyz-d50` profiles. Alpha may use a number or percentage.

`toRgb()` and `toHex()` return clipped sRGB without alpha; `toRgba()` and `toHexWithAlpha()` quantize alpha to 8 bits. `alpha()` returns the stored normalized double. Full-precision profile getters return ordered arrays: HSL `[h,s,l]`, OKLab/Lab `[L,a,b]`, OKLCH/LCH `[L,C,h]`, XYZ `[x,y,z]`, and RGB channels in each profile's own transfer curve. `toSrgb()` and wide-gamut getters preserve extended values outside `[0,1]`. Generic `toCmyk()` returns approximate percentages.

### CMYK and ICC profiles

For approximate previews, `cmyk(c,m,y,k)` and `toCmyk()` use a generic conversion. For print workflows, pass a four-component CMYK `ICC_Profile`:

```java
import java.awt.color.ICC_Profile;

ICC_Profile pressProfile = ICC_Profile.getInstance(profileBytes);
UColor inkPreview = UColor.cmyk(0, 80, 90, 10, pressProfile);
double[] deviceCmyk = UColor.rgb(180, 40, 30).toCmyk(pressProfile);
```

The profile is used through the JDK's ICC color-management engine; the caller chooses the correct press/device profile. These overloads require the standard JDK `java.desktop` module.

For any JDK `ColorSpace` or ICC profile (not only CMYK), use `fromColorSpace(...)` / `toColorSpace(...)` or `fromICCProfile(...)` / `toICCProfile(...)`. Pass native channel values in the profile's own units; conversion goes through the D50 XYZ connection space and adapts to UColor's D65 storage. The JDK CMM uses float channels, so this path has JDK/profile precision and gamut limits; the built-in mathematical RGB/XYZ APIs retain double precision.

## Terminal output

```java
import ucolor.ColorMode;
import ucolor.UColor;

UColor.css("coral").println("Hello world!");
UColor.hex("#00BFFF").bold().println("Deep Sky Blue in bold");
UColor.css("white").on(UColor.css("darkred")).println(" CRITICAL ERROR ");

// Alpha is composited against the explicit background before emitting ANSI.
UColor.rgba(255, 0, 0, 128)
    .on(UColor.rgb(255, 255, 255))
    .println("Composited over white");

// Override automatic capability detection when needed.
UColor.forceMode(ColorMode.TRUE_COLOR);
```

UColor supports ANSI 16-color, xterm 256-color and 24-bit truecolor output, plus `NONE`. Quantization uses the nearest configured palette entry in OKLab. Set custom terminal colors when the terminal theme differs from xterm's standard palette:

```java
import ucolor.TerminalPalette;

UColor.setTerminalPalette(TerminalPalette.of(myAnsi16Rgb, my256Rgb));
// Restore the standard xterm-compatible palette:
UColor.resetTerminalPalette();
```

In `AUTO` mode, a non-empty `NO_COLOR` disables output and takes precedence over `FORCE_COLOR`. `FORCE_COLOR=0` disables output; `1`, `2` and `3` select 16-color, 256-color and truecolor modes, including for redirected output. Otherwise, color requires `System.console()` and a non-`dumb` `TERM`; `COLORTERM=truecolor` or `24bit` selects truecolor, `TERM` containing `256color` selects 256 colors, and other detected terminals use ANSI 16-color mode. `forceMode(...)` overrides detection.

There is no standard API for querying every terminal's active palette or truecolor support. Automatic detection is therefore best-effort; configure `TerminalPalette` and `forceMode` for known environments. ANSI itself also has no P3 or alpha channel: wide-gamut colors are converted to sRGB for terminal output, and translucent colors must be composited over a known background first. Direct terminal output of an uncomposited translucent color throws rather than silently discarding alpha.

## Color utilities

```java
UColor start = UColor.css("coral");
UColor end = UColor.css("royalblue");

UColor mid = start.mix(end, 0.5);                    // OKLab interpolation
UColor lighter = start.lighten(0.1);                  // adds OKLCH lightness
UColor moreVivid = start.saturate(0.05);              // adds OKLCH chroma
UColor readableText = UColor.hex("#003366").bestTextColor();
double ratio = readableText.contrastRatio(UColor.hex("#003366"));

java.util.List<UColor> gradient = UColor.gradient(start, end, 8); // includes endpoints
java.util.List<UColor> rainbow = UColor.rainbow(12);
```

`lighten` and `darken` accept amounts from 0 to 1. `saturate` adds an absolute OKLCH chroma amount; a negative amount reduces chroma. WCAG contrast methods require opaque colors.

## Text and hyperlinks

```java
String styled = UColor.css("red").bold().wrap("error");
int width = UColor.visibleLength(styled); // strips ANSI and measures terminal cells
String safe = UColor.escapeAnsi(untrustedText); // renders controls visibly
String link = UColor.link("open docs", "https://example.com"); // OSC 8 when enabled
String plain = UColor.strip(styled);
```

`visibleLength` handles common combining marks, wide CJK characters, tabs, variation-selector emoji and joined emoji; exact width may still depend on the terminal's Unicode/font implementation. `strip` removes ANSI/ECMA-48 CSI, OSC, DCS and related controls, including incomplete sequences. Hyperlink URLs containing control characters are rejected.

Styles: `bold()`, `dim()`, `italic()`, `underline()`, `blink()`, `reverse()` and `strikethrough()`.

## Build and test

```bash
./gradlew build
./gradlew test
./gradlew jar
```

Requires Java 21 or newer to build. Runtime code has no external library dependencies.

## License

MIT
