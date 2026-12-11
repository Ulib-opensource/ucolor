# UColor for PHP

The PHP implementation of **UColor**, aligned with the Java API for color conversion, CSS parsing, color utilities, and terminal styling.

- PHP 8.1 or newer
- No required runtime dependencies
- Colors are immutable and stored as double-precision XYZ D65 plus normalized alpha
- The API uses Java-style camelCase names; arrays replace Java primitive arrays and lists

## Install

Install from this checkout with Composer:

```bash
cd php
composer install
```

`composer.json` provides PSR-4 autoloading for the `UColor\\` namespace. The library has no runtime packages. For simple scripts without Composer, require `autoload.php` directly.

## Quick start

```php
<?php

require __DIR__ . '/vendor/autoload.php';

use UColor\ColorMode;
use UColor\UColor;

UColor::css('coral')->bold()->println('Hello from UColor');

$blue = UColor::hex('#00BFFF');
var_export($blue->toRgb());       // [0, 191, 255]
var_export($blue->toOklch());     // [L, C, h], full precision

$rgba = UColor::rgba(255, 0, 0, 128);
echo $rgba->alpha(), PHP_EOL;     // normalized, full-precision alpha

UColor::forceMode(ColorMode::TRUE_COLOR);
```

Color values are immutable. A normalized alpha value is retained internally; `toRgba()` and `toHexWithAlpha()` quantize it only for discrete output.

## Color creation and conversion

```php
UColor::rgb(255, 100, 50);                   // clamped 8-bit sRGB
UColor::rgba(255, 100, 50, 128);             // 8-bit alpha
UColor::hex('#FC8');                         // #RGB, #RGBA, #RRGGBB, #RRGGBBAA
UColor::srgb(1.1, -0.02, 0.5);              // encoded sRGB; extended values retained
UColor::linearSrgb(0.2, 0.1, 0.8);          // linear-light sRGB
UColor::hsl(200, 80, 50);                    // hue degrees; saturation/lightness percent
UColor::hwb(200, 10, 20);                    // hue degrees; whiteness/blackness percent
UColor::oklab(0.7, 0.1, -0.1);
UColor::oklch(0.7, 0.15, 150);
UColor::lab(55, 25, -30);                    // CIE Lab D50
UColor::lch(55, 35, 310);
UColor::xyzD50(0.2, 0.3, 0.1);
UColor::xyzD65(0.2, 0.3, 0.1);
UColor::displayP3(0.2, 0.3, 0.4);
UColor::linearDisplayP3(0.2, 0.3, 0.4);
UColor::a98Rgb(0.2, 0.3, 0.4);
UColor::rec2020(0.2, 0.3, 0.4);
UColor::proPhotoRgb(0.2, 0.3, 0.4);
UColor::cmyk(0, 60, 100, 0);                 // approximate CMYK preview
```

`toRgb()`, `toRgba()`, `toHex()` and ANSI output are clipped/quantized sRGB convenience views. Use `toSrgb()`, `toLinearSrgb()`, `toXyzD50()`, `toXyzD65()` and the profile getters for floating-point coordinates, including values outside the sRGB gamut. Alpha is available through `alpha()`.

Available floating-point conversions include `toHsl()`, `toDisplayP3()`, `toLinearDisplayP3()`, `toA98Rgb()`, `toRec2020()`, `toProPhotoRgb()`, `toOklab()`, `toOklch()`, `toLab()`, `toLch()` and `toCmyk()`.

## CSS colors

`UColor::css()` supports all 148 CSS named colors, `transparent`, hex, `rgb[a]()` / `hsl[a]()` forms, `hwb()`, `lab()`, `lch()`, `oklab()`, `oklch()` and `color()`.

Supported `color()` profiles are `srgb`, `srgb-linear`, `display-p3`, `a98-rgb`, `rec2020`, `prophoto-rgb`, `xyz`, `xyz-d65` and `xyz-d50`. Names are case-insensitive, and alpha accepts a number or percentage.

```php
UColor::css('rgb(255 0 128 / 50%)');
UColor::css('hsl(200deg 70% 45%)');
UColor::css('oklch(70% 0.15 150 / 80%)');
UColor::css('color(display-p3 1 0.2 0.1)');
```

`CssColors::names()` returns the 148 catalog names; `CssColors::size()` reports the catalog size. `UColor::cssColorNames()` is a convenience alias for the list.

The parser handles static color values; browser context-dependent constructs such as `currentColor`, `var()`, `calc()` and relative colors are not resolved.

## Color utilities

```php
$start = UColor::css('coral');
$end = UColor::css('royalblue');

$midpoint = $start->mix($end, 0.5);           // OKLab interpolation
$lighter = $start->lighten(0.1);              // OKLCH lightness
$lessChroma = $start->saturate(-0.05);        // absolute OKLCH chroma change
$preview = UColor::rgba(255, 0, 0, 128)
    ->compositeOn(UColor::rgb(255, 255, 255));
$ratio = UColor::hex('#003366')->contrastRatio(UColor::hex('#FFFFFF'));
$text = UColor::hex('#003366')->bestTextColor();
$gradient = UColor::gradient($start, $end, 8); // includes both endpoints
$rainbow = UColor::rainbow(12);
```

`mix()` accepts a value in `[0, 1]` and interpolates alpha in premultiplied form. `lighten()` and `darken()` accept `[0, 1]`; `saturate()` adds an absolute chroma amount. WCAG luminance and contrast require opaque colors.

## Color-space adapters

PHP has no standard ICC color-management API equivalent to Java's `java.awt.color` package. UColor instead exposes a small adapter interface with XYZ D50 as its connection space. Built-in adapters are `SRGBColorSpace`, `LinearSRGBColorSpace`, `DisplayP3ColorSpace`, `LinearDisplayP3ColorSpace` and `XYZD50ColorSpace`; implement `ColorSpace` for other profiles or use a PHP extension/CMM in your adapter.

```php
use UColor\DisplayP3ColorSpace;
use UColor\UColor;

$space = new DisplayP3ColorSpace();
$coordinates = UColor::rgb(255, 100, 50)->toColorSpace($space);
$color = UColor::fromColorSpace($space, $coordinates, 0.8);
```

Adapters provide `numComponents()`, `name()`, `toXyzD50(array $components)` and `fromXyzD50(array $xyz)`. The generic `cmyk()` preview does not substitute for an ICC press-profile conversion; a four-component `ColorSpace` adapter can be supplied for a caller-managed CMYK workflow.

## Terminal colors, palettes and text

```php
use UColor\ColorMode;
use UColor\TerminalPalette;
use UColor\UColor;

UColor::forceMode(ColorMode::TRUE_COLOR);
UColor::setTerminalPalette(TerminalPalette::of($ansi16Rgb, $xterm256Rgb));
UColor::css('white')->on(UColor::css('darkred'))->println(' CRITICAL ERROR ');

$styled = UColor::css('red')->bold()->underline()->wrap('error');
$plain = UColor::strip($styled);
$width = UColor::visibleLength($styled);       // estimated terminal-cell width
$safe = UColor::escapeAnsi($untrustedText);    // visible control-character escapes
$link = UColor::link('open docs', 'https://example.com');
```

Modes are `AUTO`, `TRUE_COLOR`, `COLORS_256`, `COLORS_16` and `NONE`. In auto mode, `NO_COLOR` takes precedence over `FORCE_COLOR`; otherwise `FORCE_COLOR=0/1/2/3` selects none, 16-color, 256-color or truecolor output. Detection uses `stream_isatty(STDOUT)` when available, plus `TERM` and `COLORTERM`. Use `forceMode()` and `TerminalPalette` when the environment is known.

Supported styles: `bold()`, `dim()`, `italic()`, `underline()`, `blink()`, `reverse()` and `strikethrough()`. Style chains are immutable and idempotent. Translucent colors must be composited over an opaque background before ANSI output. `StyledColor::on()` supplies an explicit background.

Text utilities remove ANSI/ECMA-48 controls, preserve newlines/tabs when escaping, estimate common combining/wide/emoji cell widths and create safe OSC 8 links. Exact display width depends on terminal and Unicode/font behavior.

## Test and build

From `php/`:

```bash
composer test
composer run lint
# or
make check       # lint + tests
make test
make lint
```

For a non-default PHP executable, set `PHP_CMD` (for example, `make PHP_CMD=/path/to/php check`). The runner maintains and validates a one-to-one callback map for all 148 Java JUnit `@Test` method IDs, compares it against the Java sources on every run, executes every mapped PHP parity case independently, then runs additional PHP contract suites. The Java cases are translated contracts rather than a runtime dependency on JUnit. Java's `java.awt.color`/ICC tests are adapted to the PHP `ColorSpace` interface because PHP has no equivalent built-in ICC API.

## License

MIT
