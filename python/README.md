# UColor for Python

The Python implementation of **UColor**, the color-conversion and terminal-styling library in this multi-language repository. It follows the Java API's names and behavior where Python can express them naturally, and provides snake_case aliases for idiomatic Python use.

- Python 3.10 or newer
- No required runtime dependencies
- Optional Pillow/LittleCMS support for ICC profiles (`icc` extra)

## Install

From the repository checkout:

```bash
cd python
python -m pip install .
```

For an editable install with the test and typing tools:

```bash
python -m pip install -e '.[dev]'
```

To enable optional ICC profile conversion as well:

```bash
python -m pip install -e '.[dev,icc]'
```

## Quick start

```python
from ucolor import ColorMode, UColor

coral = UColor.css("coral")
coral.bold().println("Hello from UColor")

blue = UColor.hex("#00BFFF")
print(blue.to_rgb())       # (0, 191, 255)
print(blue.to_oklch())     # (L, C, h), full-precision values

# Alpha is retained until a discrete output view is requested.
rgba = UColor.rgba(255, 0, 0, 128)
print(rgba.alpha())
print(rgba.to_hex_with_alpha())
print(rgba.composite_on(UColor.rgb(255, 255, 255)).to_rgb())

# Override automatic terminal capability detection if needed.
UColor.force_mode(ColorMode.TRUE_COLOR)
```

## Color creation and conversion

Colors are stored as XYZ D65 coordinates and a normalized, double-precision alpha channel. Wide-gamut and extended-range coordinates are preserved. Integer RGB/RGBA, hex and ANSI output are clipped/quantized convenience views; use the floating-point getters when precision matters.

```python
UColor.rgb(255, 100, 50)                   # 8-bit sRGB integers
UColor.rgba(255, 100, 50, 128)             # 8-bit alpha
UColor.hex("#FC8")                         # #RGB, #RGBA, #RRGGBB, #RRGGBBAA
UColor.srgb(1.1, -0.02, 0.5)               # encoded sRGB; extended values retained
UColor.linear_srgb(0.2, 0.1, 0.8)          # linear-light sRGB
UColor.hsl(200, 80, 50)                    # hue degrees; saturation/lightness percent
UColor.hwb(200, 10, 20)                    # hue degrees; whiteness/blackness percent
UColor.oklab(0.7, 0.1, -0.1)
UColor.oklch(0.7, 0.15, 150)               # lightness, chroma, hue in degrees
UColor.lab(55, 25, -30)                    # CIE Lab, D50
UColor.lch(55, 35, 310)                    # CIE LCH, D50
UColor.xyz_d50(0.2, 0.3, 0.1)
UColor.xyz_d65(0.2, 0.3, 0.1)
UColor.display_p3(0.2, 0.3, 0.4)
UColor.linear_display_p3(0.2, 0.3, 0.4)
UColor.a98_rgb(0.2, 0.3, 0.4)
UColor.rec2020(0.2, 0.3, 0.4)
UColor.prophoto_rgb(0.2, 0.3, 0.4)
UColor.cmyk(0, 60, 100, 0)                 # approximate generic CMYK preview
```

The Java-style camelCase names are also supported, for example `linearSrgb`, `displayP3`, `xyzD65`, `toRgb`, `toOklch`, `toXyzD50`, `compositeOn` and `forceMode`.

Floating-point getters include `to_srgb`, `to_linear_srgb`, `to_xyz_d50`, `to_xyz_d65`, `to_hsl`, `to_hwb`, `to_lab`, `to_lch`, `to_oklab`, `to_oklch`, `to_display_p3`, `to_linear_display_p3`, `to_a98_rgb`, `to_rec2020`, `to_prophoto_rgb` and `to_cmyk`. RGB profile getters return the profile's own encoded or linear coordinates and preserve out-of-gamut values. `to_rgb`, `to_rgba`, `to_hex` and `to_hex_with_alpha` are quantized sRGB views.

## CSS colors

`UColor.css(value)` parses all 148 CSS named colors, `transparent`, hex colors, legacy and modern `rgb[a]()` / `hsl[a]()` forms, `hwb()`, `lab()`, `lch()`, `oklab()`, `oklch()` and `color()`.

Supported `color()` profiles are `srgb`, `srgb-linear`, `display-p3`, `a98-rgb`, `rec2020`, `prophoto-rgb`, `xyz`, `xyz-d65` and `xyz-d50`. CSS alpha accepts numbers or percentages. Names are case-insensitive. Unsupported functions, malformed component lists and non-finite numeric input raise `ValueError`.

```python
UColor.css("rgb(255 0 128 / 50%)")
UColor.css("hsl(200deg 70% 45%)")
UColor.css("oklch(70% 0.15 150 / 80%)")
UColor.css("color(display-p3 1 0.2 0.1)")
```

## Color utilities

```python
start, end = UColor.css("coral"), UColor.css("royalblue")
midpoint = start.mix(end, 0.5)              # OKLab interpolation
lighter = start.lighten(0.1)                # increases OKLCH lightness
less_chromatic = start.saturate(-0.05)      # changes absolute OKLCH chroma
preview = UColor.rgba(255, 0, 0, 128).composite_on(UColor.rgb(255, 255, 255))
ratio = UColor.hex("#003366").contrast_ratio(UColor.hex("#FFFFFF"))
text = UColor.hex("#003366").best_text_color()
gradient = UColor.gradient(start, end, 8)   # includes both endpoints
rainbow = UColor.rainbow(12)
```

`mix` requires an amount in `[0, 1]` and interpolates alpha in premultiplied form. `lighten` and `darken` accept amounts in `[0, 1]`; `saturate` adds an absolute chroma amount. WCAG luminance and contrast methods require opaque colors.

## Color-space adapters and ICC profiles

`ColorSpace` is a Python conversion protocol whose connection space is XYZ D50. Built-in adapters include `SRGBColorSpace`, `LinearSRGBColorSpace`, `DisplayP3ColorSpace`, `LinearDisplayP3ColorSpace` and `XYZD50ColorSpace`; implement `to_xyz_d50` and `from_xyz_d50` for a custom space.

```python
from ucolor import DisplayP3ColorSpace, UColor

space = DisplayP3ColorSpace()
coordinates = UColor.rgb(255, 100, 50).to_color_space(space)
color = UColor.from_color_space(space, coordinates, alpha=0.8)
```

ICC support is optional and uses Pillow's LittleCMS bindings. Install `ucolor[icc]`, then pass an `ICCProfile` built from profile bytes, a path, or a Pillow `ImageCmsProfile`. The adapter currently transforms through 8-bit Pillow pixels, so ICC round trips have quantization and device-profile/gamut limits; the built-in color-space math keeps double precision.

```python
from PIL import ImageCms
from ucolor import ICCProfile, UColor

profile_bytes = ImageCms.ImageCmsProfile(
    ImageCms.createProfile("sRGB")
).tobytes()
profile = ICCProfile(profile_bytes)
color = UColor.from_icc_profile(profile, (0.2, 0.4, 0.6), alpha=0.75)
device_values = color.to_icc_profile(profile)
```

The `cmyk`/`to_cmyk` ICC overloads require a four-component profile. Generic `cmyk` without a profile is only a preview conversion; use the appropriate device/press profile for print workflows.

## Terminal colors, palettes and text

```python
from ucolor import ColorMode, TerminalPalette, UColor

UColor.force_mode(ColorMode.TRUE_COLOR)
UColor.set_terminal_palette(TerminalPalette.of(my_ansi16_rgb, my_256_rgb))
UColor.css("white").on(UColor.css("darkred")).println(" CRITICAL ERROR ")
UColor.reset_terminal_palette()

styled = UColor.css("red").bold().underline().wrap("error")
plain = UColor.strip(styled)
width = UColor.visible_length(styled)       # terminal cell width, not code points
safe = UColor.escape_ansi(untrusted_text)   # displays control characters visibly
link = UColor.link("open docs", "https://example.com")
```

Modes are `AUTO`, `TRUE_COLOR`, `COLORS_256`, `COLORS_16` and `NONE`. In automatic mode, a non-empty `NO_COLOR` takes precedence over `FORCE_COLOR`; otherwise `FORCE_COLOR=0/1/2/3` selects no color, 16 colors, 256 colors or truecolor. Detection also considers console TTY status, `TERM` and `COLORTERM`. Set a custom `TerminalPalette` when the terminal theme differs from the xterm-compatible default.

Supported styles are `bold`, `dim`, `italic`, `underline`, `blink`, `reverse` and `strikethrough`; chains are immutable and repeated style methods are idempotent. Translucent colors must be composited over an opaque background before ANSI output. `StyledColor.on(background)` provides that explicit background.

Text helpers strip ANSI/ECMA-48 sequences, handle common combining marks and wide CJK/emoji terminal widths, and reject control characters in OSC 8 hyperlink URLs. Exact cell width can still vary with terminal and Unicode/font behavior.

## Test and build commands

From `python/`:

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest tests/ -q
```

The `make` equivalents are `make test`, `make mypy`, `make check` and `make build` (activate `.venv` first).

`tests/test_java_junit_parity.py` contains a **148-case pytest parametrization**, one case for each Java JUnit `@Test` method, plus an inventory check that keeps the Java and Python case names in sync. Pytest IDs retain the original Java class and method names, and the cases call the Java-style camelCase API where it is public. The remaining Python tests add Python-specific and supplemental edge coverage.

Translations use Python tuples for Java arrays/lists, Python exceptions for Java exception classes, the Python `ColorSpace` adapter protocol, and optional Pillow ICC conversion. To include all ICC cases, install `python -m pip install -e '.[dev,icc]'`; without Pillow, the ICC-dependent cases are skipped.

## Package layout

- `ucolor/ucolor.py` — immutable color value, factories, conversions, utilities and terminal entry points
- `ucolor/color_convert.py` — transfer curves, color-space transforms and palette matching
- `ucolor/css_color_parser.py`, `ucolor/css_colors.py` — CSS parsing and named-color catalog
- `ucolor/color_spaces.py` — custom color-space protocol and optional ICC adapter
- `ucolor/color_mode.py`, `ucolor/terminal_palette.py`, `ucolor/terminal_text.py` — terminal modes, palette and text utilities
- `ucolor/styled_color.py` — immutable chained styles
- `tests/` — original package tests plus parity, invalid-input, boundary and round-trip coverage

## License

MIT
