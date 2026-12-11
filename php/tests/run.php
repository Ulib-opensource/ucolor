<?php

declare(strict_types=1);

require_once __DIR__ . '/../autoload.php';

use UColor\AbstractColorSpace;
use UColor\ColorConvert;
use UColor\ColorMode;
use UColor\ColorSpace;
use UColor\CssColors;
use UColor\DisplayP3ColorSpace;
use UColor\LinearDisplayP3ColorSpace;
use UColor\LinearSRGBColorSpace;
use UColor\SRGBColorSpace;
use UColor\TerminalPalette;
use UColor\UColor;
use UColor\XYZD50ColorSpace;

function testSame(mixed $expected, mixed $actual, string $message = ''): void
{
    if ($expected instanceof UColor && $actual instanceof UColor) {
        $same = $expected->equals($actual);
    } else {
        $same = $expected === $actual;
    }
    if (!$same) {
        throw new RuntimeException(($message !== '' ? $message . ': ' : '') . sprintf(
            "expected %s, got %s",
            var_export($expected, true),
            var_export($actual, true),
        ));
    }
}

function testNear(mixed $expected, mixed $actual, float $tolerance, string $message = ''): void
{
    if (is_array($expected) && is_array($actual)) {
        if (count($expected) !== count($actual)) {
            throw new RuntimeException(($message !== '' ? $message . ': ' : '') . 'component count differs');
        }
        foreach (array_values($expected) as $index => $value) {
            testNear($value, array_values($actual)[$index], $tolerance, $message . " [{$index}]");
        }
        return;
    }
    if (!is_numeric($expected) || !is_numeric($actual) || abs((float) $expected - (float) $actual) > $tolerance) {
        throw new RuntimeException(($message !== '' ? $message . ': ' : '') . sprintf(
            'expected %s ± %.3g, got %s',
            var_export($expected, true),
            $tolerance,
            var_export($actual, true),
        ));
    }
}

function testRgbNear(array $expected, array $actual, int $tolerance = 1): void
{
    testSame(3, count($actual), 'RGB channel count');
    foreach ($expected as $index => $value) {
        if (abs($value - $actual[$index]) > $tolerance) {
            throw new RuntimeException(sprintf('RGB channel %d expected %d ± %d, got %d', $index, $value, $tolerance, $actual[$index]));
        }
    }
}

function testTrue(bool $condition, string $message = 'assertion failed'): void
{
    if (!$condition) {
        throw new RuntimeException($message);
    }
}

function testThrows(string $expected, callable $action): void
{
    try {
        $action();
    } catch (Throwable $exception) {
        if ($exception instanceof $expected) {
            return;
        }
        throw new RuntimeException(sprintf('Expected %s, caught %s: %s', $expected, get_class($exception), $exception->getMessage()), 0, $exception);
    }
    throw new RuntimeException('Expected exception ' . $expected . ' but no exception was thrown');
}

final class TestGraySpace extends AbstractColorSpace
{
    public function __construct()
    {
        parent::__construct(1, 'test gray');
    }

    public function toXyzD50(array $components): array
    {
        $this->requireComponents($components);
        $gray = (float) $components[0];
        return [$gray, $gray, $gray];
    }

    public function fromXyzD50(array $xyz): array
    {
        if (count($xyz) !== 3) {
            throw new InvalidArgumentException('Expected three XYZ values');
        }
        return [((float) $xyz[0] + (float) $xyz[1] + (float) $xyz[2]) / 3.0];
    }
}

final class TestCmykSpace extends AbstractColorSpace
{
    public function __construct()
    {
        parent::__construct(4, 'test CMYK');
    }

    public function toXyzD50(array $components): array
    {
        $this->requireComponents($components);
        [$red, $green, $blue] = ColorConvert::cmykToSrgb(
            (float) $components[0] * 100.0,
            (float) $components[1] * 100.0,
            (float) $components[2] * 100.0,
            (float) $components[3] * 100.0,
        );
        return ColorConvert::xyzD65ToD50(...ColorConvert::srgbToXyz($red, $green, $blue));
    }

    public function fromXyzD50(array $xyz): array
    {
        if (count($xyz) !== 3) {
            throw new InvalidArgumentException('Expected three XYZ values');
        }
        $xyzD65 = ColorConvert::xyzD50ToD65((float) $xyz[0], (float) $xyz[1], (float) $xyz[2]);
        $rgb = ColorConvert::xyzD65ToSrgbEncoded(...$xyzD65);
        return array_map(static fn (float $channel): float => $channel / 100.0, ColorConvert::rgbToCmyk(...$rgb));
    }
}

final class TestBrokenSpace extends AbstractColorSpace
{
    public function __construct(private readonly array $xyz, private readonly array $native)
    {
        parent::__construct(3, 'broken test space');
    }

    public function toXyzD50(array $components): array
    {
        $this->requireComponents($components);
        return $this->xyz;
    }

    public function fromXyzD50(array $xyz): array
    {
        return $this->native;
    }
}

/** Supplementary PHP contract suite covering conversion edges and adapter validation. */
function testColorConversionContracts(): void
{
    testSame([0.0, 0.0, 0.0], UColor::rgb(0, 0, 0)->toXyzD65());
    testNear([0.4123907993, 0.2126390059, 0.0193308187], UColor::rgb(255, 0, 0)->toXyzD65(), 1.0e-10);
    testNear([0.9504559271, 1.0000000001, 1.0890577509], UColor::rgb(255, 255, 255)->toXyzD65(), 1.0e-9);
    testNear([1.0, 0.0, 0.0], UColor::rgb(255, 0, 0)->toSrgb(), 1.0e-9);
    testNear([1.0, 1.0, 1.0], UColor::rgb(255, 255, 255)->toSrgb(), 1.0e-9);

    foreach ([[0.02, 0.25, 0.96], [0.4, 0.7, 0.15], [0.98, 0.13, 0.61], [0.21, 0.82, 0.47]] as $sample) {
        $srgb = UColor::srgb(...$sample);
        testNear($sample, $srgb->toSrgb(), 2.0e-7, 'sRGB');
        $linear = $srgb->toLinearSrgb();
        testNear($sample, UColor::linearSrgb(...$linear)->toSrgb(), 2.0e-7, 'linear sRGB transfer');
        testNear($sample, UColor::displayP3(...$sample)->toDisplayP3(), 2.0e-6, 'Display-P3');
        testNear($sample, UColor::linearDisplayP3(...$sample)->toLinearDisplayP3(), 2.0e-6, 'linear Display-P3');
        testNear($sample, UColor::a98Rgb(...$sample)->toA98Rgb(), 4.0e-5, 'A98');
        testNear($sample, UColor::rec2020(...$sample)->toRec2020(), 4.0e-5, 'Rec. 2020');
        testNear($sample, UColor::proPhotoRgb(...$sample)->toProPhotoRgb(), 4.0e-5, 'ProPhoto RGB');
    }
    testNear([1.2, -0.1, 0.5], UColor::srgb(1.2, -0.1, 0.5)->toSrgb(), 2.0e-7);
    testNear([1.2, -0.1, 0.5], UColor::linearSrgb(1.2, -0.1, 0.5)->toLinearSrgb(), 2.0e-7);
    testNear([-0.2, 0.3, 1.1], UColor::displayP3(-0.2, 0.3, 1.1)->toDisplayP3(), 2.0e-6);
    testNear([-0.1, 0.7, 1.1], UColor::a98Rgb(-0.1, 0.7, 1.1)->toA98Rgb(), 4.0e-5);
    testNear([-0.1, 0.7, 1.1], UColor::rec2020(-0.1, 0.7, 1.1)->toRec2020(), 4.0e-5);
    testNear([-0.05, 0.3, 1.2], UColor::proPhotoRgb(-0.05, 0.3, 1.2)->toProPhotoRgb(), 4.0e-5);
    $p3 = UColor::displayP3(1.2, -0.1, 0.5);
    testTrue($p3->toSrgb()[0] > 1.0 || $p3->toSrgb()[1] < 0.0, 'out-of-gamut sRGB coordinates are retained');

    foreach ([[0.0, 0.0, 0.0], [0.2, 0.3, 0.4], [0.95, 0.12, 0.76], [1.0, 1.0, 1.0]] as $xyz) {
        $color = UColor::xyzD65(...$xyz);
        testSame($xyz, $color->toXyzD65());
        $d50 = $color->toXyzD50();
        testNear($xyz, UColor::xyzD50(...$d50)->toXyzD65(), 3.0e-6, 'D50/D65 adaptation');
        $lab = $color->toLab();
        testNear($lab, UColor::lab(...$lab)->toLab(), 2.0e-4, 'CIE Lab');
        $lch = $color->toLch();
        $lchRoundTrip = UColor::lch(...$lch)->toLch();
        testNear(array_slice($lch, 0, 2), array_slice($lchRoundTrip, 0, 2), 2.0e-4, 'CIE LCH');
        $oklab = $color->toOklab();
        testNear($oklab, UColor::oklab(...$oklab)->toOklab(), 2.0e-6, 'OKLab');
        $oklch = $color->toOklch();
        $oklchRoundTrip = UColor::oklch(...$oklch)->toOklch();
        testNear(array_slice($oklch, 0, 2), array_slice($oklchRoundTrip, 0, 2), 2.0e-6, 'OKLCH');
    }
    testSame([0.0, 0.0, 0.0, 100.0], UColor::rgb(0, 0, 0)->toCmyk());
    testNear([0.0, 100.0, 100.0, 0.0], UColor::rgb(255, 0, 0)->toCmyk(), 1.0e-10);
    testSame([0, 0, 0], UColor::cmyk(50, 50, 50, 100)->toRgb());
    testSame([255, 255, 255], UColor::cmyk(0, 0, 0, 0)->toRgb());
    testSame([0, 128, 255], UColor::cmyk(100, 50, 0, 0)->toRgb());

    $preciseAlpha = 0.123456789123;
    $alphaColor = UColor::displayP3(0.2, 0.4, 0.6, $preciseAlpha);
    testSame($preciseAlpha, $alphaColor->alpha());
    testSame(31, $alphaColor->toRgba()[3]);
    testSame(0.0, UColor::xyzD65(0.2, 0.3, 0.4, -3.0)->alpha());
    testSame(1.0, UColor::xyzD65(0.2, 0.3, 0.4, 3.0)->alpha());
    testSame($preciseAlpha, $alphaColor->lighten(0.1)->alpha());
    testSame($preciseAlpha, $alphaColor->darken(0.1)->alpha());
    testSame($preciseAlpha, $alphaColor->saturate(0.05)->alpha());
    testNear(1.0 - (1.0 - $preciseAlpha) * (1.0 - UColor::rgba(10, 20, 30, 100)->alpha()),
        $alphaColor->compositeOn(UColor::rgba(10, 20, 30, 100))->alpha(), 1.0e-15);

    $nan = NAN;
    $inf = INF;
    foreach ([
        static fn () => UColor::srgb($nan, 0, 0),
        static fn () => UColor::linearSrgb(0, $inf, 0),
        static fn () => UColor::hsl($nan, 50, 50),
        static fn () => UColor::hwb(0, 50, $inf),
        static fn () => UColor::displayP3($nan, 0, 0),
        static fn () => UColor::linearDisplayP3(0, $inf, 0),
        static fn () => UColor::a98Rgb(0, 0, $nan),
        static fn () => UColor::rec2020(0, $inf, 0),
        static fn () => UColor::proPhotoRgb($nan, 0, 0),
        static fn () => UColor::xyzD65(0, $nan, 0),
        static fn () => UColor::xyzD50(0, 0, $inf),
        static fn () => UColor::lab($nan, 0, 0),
        static fn () => UColor::lch(50, $inf, 0),
        static fn () => UColor::oklab(0.5, 0, $nan),
        static fn () => UColor::oklch(0.5, $inf, 0),
        static fn () => UColor::cmyk(0, 0, $nan, 0),
        static fn () => UColor::srgb(0, 0, 0, $nan),
    ] as $factory) {
        testThrows(InvalidArgumentException::class, $factory);
    }
    testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->mix(UColor::rgb(4, 5, 6), NAN));
    testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->lighten(INF));

    foreach ([new SRGBColorSpace(), new LinearSRGBColorSpace(), new XYZD50ColorSpace(), new TestGraySpace()] as $space) {
        $source = UColor::rgb(73, 126, 201);
        $native = $source->toColorSpace($space);
        testSame($space->numComponents(), count($native));
        $roundTrip = UColor::fromColorSpace($space, $native, 0.37);
        testNear($native, $roundTrip->toColorSpace($space), 3.0e-3, $space->name());
        testSame(0.37, $roundTrip->alpha());
    }
    $srgbSpace = new SRGBColorSpace();
    $native = [0.2, 0.4, 0.6];
    $converted = UColor::fromColorSpace($srgbSpace, $native, 0.625);
    $native[0] = 0.99;
    testSame(0.625, $converted->alpha());
    testNear([0.2, 0.4, 0.6], $converted->toColorSpace($srgbSpace), 2.0e-3);
    testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace($srgbSpace, [0.2, 0.4]));
    testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace($srgbSpace, [0.2, NAN, 0.4]));
    testThrows(TypeError::class, static fn () => UColor::fromColorSpace(null, [0.2, 0.4, 0.6]));
    testThrows(TypeError::class, static fn () => UColor::rgb(1, 2, 3)->toColorSpace(null));
    testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace(new TestBrokenSpace([0, 1], [0, 0, 0]), [0, 0, 0]));
    testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace(new TestBrokenSpace([NAN, 0, 0], [0, 0, 0]), [0, 0, 0]));
    testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->toColorSpace(new TestBrokenSpace([0, 0, 0], [0, INF, 0])));
    testThrows(InvalidArgumentException::class, static fn () => UColor::cmyk(0, 100, 100, 0, new SRGBColorSpace()));
    $cmykSpace = new TestCmykSpace();
    $cmyk = UColor::cmyk(0, 100, 100, 0, $cmykSpace);
    testRgbNear([255, 0, 0], $cmyk->toRgb(), 1);
    testNear([0, 100, 100, 0], UColor::rgb(255, 0, 0)->toCmyk($cmykSpace), 2.0e-3);
}

function testColorFeatures(): void
{
    $color = UColor::hex('#F008');
    testSame([255, 0, 0, 136], $color->toRgba());
    testSame('#FF000088', $color->toHexWithAlpha());
    testSame($color->toRgba(), UColor::hex($color->toHexWithAlpha())->toRgba());
    testSame('#FF0000', $color->toHex());
    testSame([255, 0, 50, 255], UColor::rgba(300, -1, 50, 300)->toRgba());
    testTrue(!UColor::rgb(1, 2, 3)->equals(UColor::rgba(1, 2, 3, 254)));
    testSame([0, 0, 0, 0], UColor::css('transparent')->toRgba());
    testSame([17, 34, 51, 128], UColor::hex('#11223380')->toRgba());
    $translucent = UColor::rgba(255, 0, 0, 128);
    testThrows(LogicException::class, static fn () => $translucent->fg());
    testThrows(LogicException::class, static fn () => $translucent->wrap('text'));
    UColor::forceMode(ColorMode::NONE);
    testSame('text', $translucent->wrap('text'));
    UColor::forceMode(ColorMode::TRUE_COLOR);
    $white = UColor::rgb(255, 255, 255);
    testSame([255, 187, 187, 255], $translucent->compositeOn($white)->toRgba());
    $styled = $translucent->on($white)->wrap('X');
    testTrue(str_contains($styled, "\033[38;2;255;187;187m"));
    testTrue(str_contains($styled, "\033[48;2;255;255;255m"));
    testSame([255, 0, 0], UColor::cmyk(0, 100, 100, 0)->toRgb());
    testSame([0, 0, 0], UColor::cmyk(0, 0, 0, 100)->toRgb());
    testNear([0, 100, 100, 0], UColor::rgb(255, 0, 0)->toCmyk(), 1.0e-9);
    testSame([255, 0, 0], UColor::displayP3(1, 0, 0)->toRgb());
    testSame([0, 255, 0], UColor::displayP3(0, 1, 0)->toRgb());
    $red = UColor::css('red');
    $blue = UColor::css('blue');
    testTrue($red->equals($red->mix($blue, 0.0)));
    testTrue($blue->equals($red->mix($blue, 1.0)));
    testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, 1.1));
    testSame(5, count(UColor::gradient($red, $blue, 5)));
    testSame(7, count(UColor::rainbow(7)));
    testTrue($red->lighten(0.1)->toOklch()[0] > $red->toOklch()[0]);
    testTrue($red->darken(0.1)->toOklch()[0] < $red->toOklch()[0]);
    testTrue($red->saturate(0.05)->toOklch()[1] > $red->toOklch()[1]);
    testSame(21.0, UColor::rgb(0, 0, 0)->contrastRatio(UColor::rgb(255, 255, 255)));
    testTrue(UColor::rgb(255, 255, 255)->bestTextColor()->equals(UColor::rgb(0, 0, 0)));
    testThrows(LogicException::class, static fn () => $translucent->relativeLuminance());
}

function testConversions(): void
{
    $color = UColor::rgb(255, 100, 50);
    testSame('#FF6432', $color->toHex());
    testSame($color->toRgb(), UColor::hex($color->toHex())->toRgb());
    testSame([255, 100, 50], UColor::hex('#FF6432')->toRgb());
    testSame([255, 0, 0], UColor::hex('#F00')->toRgb());
    testRgbNear([173, 216, 230], UColor::hsl(...UColor::rgb(173, 216, 230)->toHsl())->toRgb(), 1);
    testRgbNear([255, 100, 50], UColor::oklch(...$color->toOklch())->toRgb(), 2);
    testSame([255, 127, 80], UColor::css('coral')->toRgb());
    testSame('#FF7F50', UColor::css('coral')->toHex());
    testSame(3, count(UColor::css('coral')->toHsl()));
}

function testCssParserCoverage(): void
{
    testSame(148, CssColors::size());
    foreach (CssColors::names() as $name) {
        testSame(CssColors::get($name), UColor::css($name)->toRgb(), 'named color ' . $name);
        testSame(CssColors::get($name), UColor::css(strtoupper($name))->toRgb(), 'case-insensitive ' . $name);
    }
    testSame(UColor::css('aqua'), UColor::css('cyan'));
    testSame(UColor::css('fuchsia'), UColor::css('magenta'));
    testTrue(!in_array('transparent', CssColors::names(), true));
    testSame([0, 0, 0, 0], UColor::css('transparent')->toRgba());
    testSame([170, 187, 204, 221], UColor::css('#abcd')->toRgba());
    testSame([255, 0, 128, 128], UColor::css('rgb(255 0 128 / 50%)')->toRgba());
    testSame([0, 255, 0, 64], UColor::css('rgba(0, 255, 0, 0.25)')->toRgba());
    testNear([0.5, 10.25 / 255.0, 20.5 / 255.0], UColor::css('rgb(127.5 10.25 20.5 / 10%)')->toSrgb(), 1.0e-8);
    testSame([0, 255, 255, 255], UColor::css('rgb(-10 300 999 / 150%)')->toRgba());
    testSame([0, 255, 0], UColor::css('hsl(120deg 100% 50%)')->toRgb());
    testSame([0, 255, 255], UColor::css('hsl(200grad 100% 50%)')->toRgb());
    testSame([0, 255, 255], UColor::css('hsl(0.5turn 100% 50%)')->toRgb());
    testSame([0, 255, 255], UColor::css('hsl(0.5turn 100% 50%)')->toRgb());
    testSame([255, 0, 0, 128], UColor::css('hsla(-360 100% 50% / 50%)')->toRgba());
    testSame([255, 255, 255], UColor::css('hwb(0 100% 0%)')->toRgb());
    testNear([50, 0, 0], UColor::css('lab(50 0 0)')->toLab(), 1.0e-4);
    testNear([0.5, 0.04, -0.04], UColor::css('oklab(50% 10% -10%)')->toOklab(), 2.0e-6);
    testNear([0.7, 0.1, 40], UColor::css('oklch(70% 0.1 40)')->toOklch(), 2.0e-5);
    testNear([0.2, 0.3, 0.4], UColor::css('color(display-p3 0.2 0.3 0.4)')->toDisplayP3(), 2.0e-6);
    testNear([0.2, 0.3, 0.4], UColor::css('color(a98-rgb 0.2 0.3 0.4)')->toA98Rgb(), 2.0e-5);
    testNear([0.2, 0.3, 0.4], UColor::css('color(rec2020 0.2 0.3 0.4)')->toRec2020(), 2.0e-5);
    testNear([0.2, 0.3, 0.4], UColor::css('color(prophoto-rgb 0.2 0.3 0.4)')->toProPhotoRgb(), 2.0e-5);
    testSame([188, 188, 188], UColor::css('color(srgb-linear 0.5 0.5 0.5)')->toRgb());
    foreach ([
        '', '   ', 'notacolor', 'currentColor', '#12', '#ggg', '#12345',
        'rgb(1 2)', 'rgb(1 2 3 / 0.2 / 0.3)', 'rgb(1 two 3)', 'rgb(1 NaN 3)',
        'hsl(20% 50% 50%)', 'lab(50 0)', 'lch(50 -1 20)', 'oklch(0.5 -0.1 20)',
        'color(unknown-space 0 0 0)', 'unsupported(1 2 3)',
    ] as $invalid) {
        testThrows(InvalidArgumentException::class, static fn () => UColor::css($invalid));
    }
    testThrows(InvalidArgumentException::class, static fn () => UColor::css('pasunecouleur'));
    testThrows(TypeError::class, static fn () => UColor::css(null));
}

function testHslContracts(): void
{
    testRgbNear([255, 0, 0], UColor::hsl(0, 100, 50)->toRgb());
    testRgbNear([0, 255, 0], UColor::hsl(120, 100, 50)->toRgb());
    testRgbNear([0, 0, 255], UColor::hsl(240, 100, 50)->toRgb());
    testSame([255, 255, 255], UColor::hsl(0, 0, 100)->toRgb());
    testSame([0, 0, 0], UColor::hsl(0, 0, 0)->toRgb());
    testRgbNear([128, 128, 128], UColor::hsl(0, 0, 50)->toRgb());
    testSame(UColor::hsl(0, 100, 50)->toRgb(), UColor::hsl(360, 100, 50)->toRgb());
    testSame(UColor::hsl(330, 100, 50)->toRgb(), UColor::hsl(-30, 100, 50)->toRgb());
    testNear([0, 100, 50], UColor::rgb(255, 0, 0)->toHsl(), 0.5);
    testNear([0, 0, 0], UColor::rgb(0, 0, 0)->toHsl(), 0.1);
    testNear([0, 0, 100], UColor::rgb(255, 255, 255)->toHsl(), 0.1);
}

function testOklchContracts(): void
{
    testRgbNear([0, 0, 0], UColor::oklch(0, 0, 0)->toRgb());
    testRgbNear([255, 255, 255], UColor::oklch(1, 0, 0)->toRgb());
    $gray = UColor::oklch(0.5, 0, 0)->toRgb();
    testTrue(abs($gray[0] - $gray[1]) <= 1 && abs($gray[1] - $gray[2]) <= 1);
    foreach ([[255, 100, 50], [0, 200, 100], [50, 50, 200]] as $rgb) {
        testRgbNear($rgb, UColor::oklch(...UColor::rgb(...$rgb)->toOklch())->toRgb(), 2);
    }
    testNear([0, 0], array_slice(UColor::rgb(0, 0, 0)->toOklch(), 0, 2), 0.01);
    testNear([1, 0], array_slice(UColor::rgb(255, 255, 255)->toOklch(), 0, 2), 0.01);
    testSame(UColor::oklch(0.5, 0.15, 140)->toRgb(), UColor::oklch(0.5, 0.15, 500)->toRgb());
}

function testStyleContracts(): void
{
    UColor::forceMode(ColorMode::TRUE_COLOR);
    $color = UColor::rgb(12, 34, 56);
    $codes = ['bold' => 1, 'dim' => 2, 'italic' => 3, 'underline' => 4, 'blink' => 5, 'reverse' => 7, 'strikethrough' => 9];
    foreach ($codes as $name => $code) {
        $styled = $color->{$name}();
        testTrue(str_contains($styled->fg(), "\033[{$code}m"));
        testTrue(str_ends_with($styled->wrap('text'), "text\033[0m"));
    }
    $bold = $color->bold();
    $chain = $bold->bold()->italic()->underline()->strikethrough()->italic();
    testSame("\033[1m" . $color->fg(), $bold->fg());
    testSame("\033[1m\033[3m\033[4m\033[9m" . $color->fg(), $chain->fg());
    testSame($chain->fg() . "x\033[0m", $chain->wrap('x'));
    $foreground = UColor::css('white');
    $background = UColor::css('darkred');
    $styled = $foreground->bold()->on($background)->italic();
    testTrue(str_contains($styled->wrap('X'), "\033[1m\033[3m"));
    testTrue(str_contains($styled->wrap('X'), $background->bg()));
    testSame($background->bg(), $styled->bg());
    UColor::forceMode(ColorMode::NONE);
    testSame('plain', $foreground->bold()->underline()->wrap('plain'));
    testSame('', $foreground->bold()->fg());
    UColor::forceMode(ColorMode::TRUE_COLOR);
    $buffer = fopen('php://temp', 'w+b');
    $color->printTo($buffer, 'direct');
    $color->bold()->printTo($buffer, ' styled');
    rewind($buffer);
    testSame($color->wrap('direct') . $color->bold()->wrap(' styled'), stream_get_contents($buffer));
    fclose($buffer);
}

function testStyledColorContracts(): void
{
    UColor::forceMode(ColorMode::TRUE_COLOR);
    $color = UColor::rgb(1, 2, 3);
    $prefix = "\033[1m\033[3m\033[4m\033[9m" . $color->fg();
    $chain = $color->bold()->bold()->italic()->underline()->strikethrough()->italic();
    testSame($prefix, $chain->fg());
    testSame($prefix . "content\033[0m", $chain->wrap('content'));
    testSame("StyledColor(fg=UColor(r=1, g=2, b=3), bg=null, styles=[1, 3, 4, 9])", $chain->toString());
    $background = UColor::rgb(0, 0, 255);
    $withBg = $color->bold()->on($background)->italic();
    testTrue(str_ends_with($withBg->wrap('content'), "content\033[0m"));
    testSame($background->bg(), $withBg->bg());
    $translucent = UColor::rgba(255, 0, 0, 128);
    testThrows(LogicException::class, static fn () => $translucent->bold()->fg());
    testThrows(LogicException::class, static fn () => $translucent->italic()->wrap('x'));
    $white = UColor::rgb(255, 255, 255);
    $rendered = $translucent->bold()->on($white)->wrap('x');
    testTrue(str_contains($rendered, "\033[38;2;255;187;187m"));
    testTrue(str_contains($rendered, $white->bg()));
    testSame('x', UColor::strip($rendered));
    testThrows(LogicException::class, static fn () => UColor::rgb(1, 2, 3)->on(UColor::rgba(0, 0, 0, 128))->wrap('x'));
    UColor::forceMode(ColorMode::NONE);
    testSame('plain', $translucent->bold()->wrap('plain'));
    testSame('', $translucent->bold()->fg());
}

function testTerminalColorContracts(): void
{
    testSame(ColorMode::NONE, UColor::detectMode(true, ['NO_COLOR' => '1', 'FORCE_COLOR' => '3']));
    testSame(ColorMode::NONE, UColor::detectMode(false, ['FORCE_COLOR' => '0']));
    testSame(ColorMode::COLORS_16, UColor::detectMode(false, ['FORCE_COLOR' => '1']));
    testSame(ColorMode::COLORS_256, UColor::detectMode(false, ['FORCE_COLOR' => '2']));
    testSame(ColorMode::TRUE_COLOR, UColor::detectMode(false, ['FORCE_COLOR' => '3']));
    testSame(ColorMode::NONE, UColor::detectMode(false, ['TERM' => 'xterm-256color']));
    testSame(ColorMode::NONE, UColor::detectMode(true, ['TERM' => 'dumb', 'COLORTERM' => 'truecolor']));
    testSame(ColorMode::TRUE_COLOR, UColor::detectMode(true, ['TERM' => 'xterm', 'COLORTERM' => 'TRUECOLOR']));
    testSame(ColorMode::COLORS_256, UColor::detectMode(true, ['TERM' => 'xterm-256color']));
    testSame(ColorMode::COLORS_16, UColor::detectMode(true, ['TERM' => 'xterm']));
    testSame(ColorMode::COLORS_16, UColor::detectMode(true, ['NO_COLOR' => '']));
    UColor::forceMode(ColorMode::COLORS_16);
    testSame("\033[91m", UColor::rgb(255, 0, 0)->fg());
    testSame("\033[101m", UColor::rgb(255, 0, 0)->bg());
    testSame("\033[97m", UColor::rgb(255, 255, 255)->fg());
    UColor::forceMode(ColorMode::COLORS_256);
    testSame(ColorConvert::rgbTo256(128, 128, 128), TerminalPalette::standard()->nearest256(128, 128, 128));
    testSame("\033[38;5;244m", UColor::rgb(128, 128, 128)->fg());
    testSame("\033[48;5;244m", UColor::rgb(128, 128, 128)->bg());
    UColor::forceMode(ColorMode::TRUE_COLOR);
    testTrue(UColor::isSupported() && UColor::is24BitSupported());
    testSame("\033[38;2;12;34;56m", UColor::rgb(12, 34, 56)->fg());
    UColor::forceMode(ColorMode::NONE);
    testTrue(!UColor::isSupported() && !UColor::is24BitSupported());
    testSame('', UColor::rgba(20, 30, 40, 254)->fg());
    testThrows(TypeError::class, static fn () => UColor::forceMode(null));
}

function testTerminalPaletteContracts(): void
{
    foreach ([
        [false, [], ColorMode::NONE],
        [true, [], ColorMode::COLORS_16],
        [true, ['TERM' => 'dumb'], ColorMode::NONE],
        [true, ['TERM' => 'xterm-256color'], ColorMode::COLORS_256],
        [true, ['COLORTERM' => '24bit'], ColorMode::TRUE_COLOR],
        [true, ['NO_COLOR' => ' ', 'FORCE_COLOR' => '3'], ColorMode::NONE],
        [false, ['FORCE_COLOR' => 'unexpected'], ColorMode::TRUE_COLOR],
    ] as [$tty, $env, $expected]) {
        testSame($expected, UColor::detectMode($tty, $env));
    }
    UColor::forceMode(ColorMode::TRUE_COLOR);
    $translucent = UColor::rgba(20, 30, 40, 254);
    foreach ([ColorMode::TRUE_COLOR, ColorMode::COLORS_256, ColorMode::COLORS_16] as $mode) {
        UColor::forceMode($mode);
        testThrows(LogicException::class, static fn () => $translucent->fg());
        testThrows(LogicException::class, static fn () => $translucent->wrap('text'));
    }
    UColor::forceMode(ColorMode::NONE);
    testSame('text', $translucent->wrap('text'));

    $colors16 = [];
    for ($index = 0; $index < 16; $index++) {
        $colors16[] = [$index * 17, (15 - $index) * 17, ($index * 37) & 255];
    }
    UColor::setTerminalPalette(TerminalPalette::ansi16($colors16));
    UColor::forceMode(ColorMode::COLORS_16);
    foreach ($colors16 as $index => $rgb) {
        $foreground = $index < 8 ? 30 + $index : 90 + $index - 8;
        $background = $index < 8 ? 40 + $index : 100 + $index - 8;
        testSame("\033[{$foreground}m", UColor::rgb(...$rgb)->fg());
        testSame("\033[{$background}m", UColor::rgb(...$rgb)->bg());
    }
    $colors256 = [];
    for ($index = 0; $index < 256; $index++) {
        $colors256[] = [0, 1, $index];
    }
    UColor::setTerminalPalette(TerminalPalette::colors256($colors256));
    UColor::forceMode(ColorMode::COLORS_256);
    foreach ($colors256 as $index => $rgb) {
        testSame("\033[38;5;{$index}m", UColor::rgb(...$rgb)->fg());
        testSame("\033[48;5;{$index}m", UColor::rgb(...$rgb)->bg());
    }

    $source16 = array_fill(0, 16, [0, 0, 0]);
    $source256 = array_fill(0, 256, [0, 0, 0]);
    $source16[1] = [255, 0, 0];
    $source256[42] = [255, 0, 0];
    $palette = TerminalPalette::of($source16, $source256);
    $source16[1][0] = 0;
    $source256[42][0] = 0;
    UColor::setTerminalPalette($palette);
    UColor::forceMode(ColorMode::COLORS_16);
    testSame("\033[31m", UColor::rgb(255, 0, 0)->fg());
    UColor::forceMode(ColorMode::COLORS_256);
    testSame("\033[38;5;42m", UColor::rgb(255, 0, 0)->fg());
    testSame("\033[38;5;0m", UColor::rgb(0, 0, 0)->fg());

    testSame(256, count(ColorConvert::standardXterm256Palette()));
    $xterm = ColorConvert::standardXterm256Palette();
    testSame([0, 0, 0], $xterm[16]);
    testSame([0, 0, 255], $xterm[21]);
    testSame([255, 0, 0], $xterm[196]);
    testSame([255, 255, 255], $xterm[231]);
    testSame([8, 8, 8], $xterm[232]);
    testSame([238, 238, 238], $xterm[255]);
    UColor::setTerminalPalette(TerminalPalette::of(array_fill(0, 16, [0, 0, 0]), array_fill(0, 256, [0, 0, 0])));
    UColor::forceMode(ColorMode::COLORS_16);
    testSame("\033[30m", UColor::rgb(0, 0, 0)->fg());
    UColor::forceMode(ColorMode::COLORS_256);
    testSame("\033[38;5;0m", UColor::rgb(0, 0, 0)->fg());
    testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::ansi16(array_fill(0, 15, [0, 0, 0])));
    testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::colors256(array_fill(0, 255, [0, 0, 0])));
    testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::ansi16([[0, 0]] + array_fill(0, 15, [0, 0, 0])));
    testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::ansi16([[-1, 0, 0], ...array_fill(0, 15, [0, 0, 0])]));
    testThrows(TypeError::class, static fn () => UColor::setTerminalPalette(null));
    UColor::resetTerminalPalette();
}

function testTerminalTextContracts(): void
{
    testSame('plain', UColor::strip("\033[31mplain\033[0m"));
    testSame('plain', UColor::strip("\u{009B}31mplain\u{009B}0m"));
    testSame('text', UColor::strip("\033]0;title\007text"));
    testSame('text', UColor::strip("\033]8;;https://example.test\033\\text\033]8;;\033\\"));
    testSame('text', UColor::strip("\033Pdcs payload\033\\text"));
    testSame('designation', UColor::strip("\033(Bdesignation"));
    testSame('visible', UColor::strip("visible\033[31"));
    testSame("ABC\n\r\tDE", UColor::strip("A\000B\177C\n\r\tD\u{0085}E"));
    foreach ([
        ['', 0], ['hello', 5], ["\tX", 9], ["abcd\t", 8], ["alpha\nlonger", 6],
        ["0123456789\n中", 10], ["e\u{0301}", 1], ['中', 2], ['漢字', 4],
        ["A\u{FE0F}", 2], ['❤️', 2], ['👍🏽', 2], ['👩‍💻', 2], ['👨‍👩‍👧‍👦', 2], ['🇫🇷', 2], ['🇦🇧🇨', 4],
        ["\033[31mred\033[0m", 3],
    ] as [$text, $width]) {
        testSame($width, UColor::visibleLength($text), 'visible width ' . $text);
    }
    testSame("A␀B␍C␛[31mD␡E�F�G", UColor::escapeAnsi("A\000B\rC\033[31mD\177E\u{0080}F\u{009F}G"));
    testSame("line\n\tindent", UColor::escapeAnsi("line\n\tindent"));
    $url = 'https://example.test/path?q=a%20b';
    $linked = UColor::link("open\033[31m docs", $url);
    testSame("\033]8;;{$url}\033\\open␛[31m docs\033]8;;\033\\", $linked);
    testSame('open␛[31m docs', UColor::strip($linked));
    UColor::forceMode(ColorMode::NONE);
    testSame('open␛[31m docs', UColor::link("open\033[31m docs", $url));
    testThrows(InvalidArgumentException::class, static fn () => UColor::link('text', "https://x\n.test"));
    testThrows(TypeError::class, static fn () => UColor::visibleLength(null));
}

function testUColorApiContracts(): void
{
    testSame([0, 255, 17], UColor::rgb(-1, 300, 17)->toRgb());
    testSame([255, 0, 17, 255], UColor::rgba(300, -1, 17, 999)->toRgba());
    testSame([170, 187, 204, 221], UColor::hex('#AbCd')->toRgba());
    testSame([17, 34, 51, 128], UColor::hex('#11223380')->toRgba());
    foreach (['', '#', '12', '12345', '1234567', '123456789', '##123456', '#12xz56'] as $invalid) {
        testThrows(InvalidArgumentException::class, static fn () => UColor::hex($invalid));
    }
    $alpha = 0.3141592653589793;
    $families = [
        UColor::hsla(20, 50, 50, $alpha), UColor::srgb(0.2, 0.3, 0.4, $alpha),
        UColor::linearSrgb(0.2, 0.3, 0.4, $alpha), UColor::hwba(20, 10, 10, $alpha),
        UColor::oklcha(0.6, 0.1, 20, $alpha), UColor::oklaba(0.6, 0.1, -0.1, $alpha),
        UColor::laba(60, 10, -10, $alpha), UColor::lcha(60, 10, 20, $alpha),
        UColor::cmyka(20, 30, 40, 10, $alpha), UColor::displayP3(0.2, 0.3, 0.4, $alpha),
        UColor::linearDisplayP3(0.2, 0.3, 0.4, $alpha), UColor::a98Rgb(0.2, 0.3, 0.4, $alpha),
        UColor::rec2020(0.2, 0.3, 0.4, $alpha), UColor::proPhotoRgb(0.2, 0.3, 0.4, $alpha),
        UColor::xyzD65(0.2, 0.3, 0.4, $alpha), UColor::xyzD50(0.2, 0.3, 0.4, $alpha),
        UColor::fromColorSpace(new SRGBColorSpace(), [0.2, 0.3, 0.4], $alpha),
    ];
    foreach ($families as $value) {
        testSame($alpha, $value->alpha());
    }
    $color = UColor::srgb(0.2, 0.4, 0.6, 0.8);
    foreach ([$color->toRgb(), $color->toSrgb(), $color->toLinearSrgb(), $color->toXyzD65(), $color->toXyzD50(),
        $color->toHsl(), $color->toDisplayP3(), $color->toLinearDisplayP3(), $color->toA98Rgb(), $color->toRec2020(),
        $color->toProPhotoRgb(), $color->toOklab(), $color->toOklch(), $color->toLab(), $color->toLch()] as $vector) {
        testSame(3, count($vector));
    }
    testSame(4, count($color->toRgba()));
    testSame(4, count($color->toCmyk()));
    $first = UColor::rgb(1, 2, 3);
    $same = UColor::srgb(1 / 255.0, 2 / 255.0, 3 / 255.0);
    testTrue($first->equals($same));
    testSame($first->hashCode(), $same->hashCode());
    testSame('UColor(r=1, g=2, b=3)', $first->toString());
    testTrue(!$first->equals(UColor::rgba(1, 2, 3, 254)));
    testSame('#FF6432', UColor::rgb(255, 100, 50)->toHex());
    testSame('#11223380', UColor::hex('#11223380')->toHexWithAlpha());
    $red = UColor::rgb(255, 0, 0);
    $blue = UColor::rgb(0, 0, 255);
    testTrue($red->compositeOn($blue)->equals($red));
    testSame([255, 187, 187, 255], UColor::rgba(255, 0, 0, 128)->compositeOn(UColor::rgb(255, 255, 255))->toRgba());
    testSame([0, 0, 188, 255], UColor::rgba(0, 0, 255, 128)->compositeOn(UColor::rgb(0, 0, 0))->toRgba());
    testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, -0.01));
    testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, NAN));
    testTrue(UColor::srgb(0.4, 0.3, 0.2, 0.37)->lighten(0.1)->alpha() === 0.37);
    testTrue(UColor::rgb(0, 0, 0)->bestTextColor()->equals(UColor::rgb(255, 255, 255)));
    testSame(9, count(UColor::gradient($first, $blue, 9)));
    testSame(24, count(UColor::rainbow(24)));
}

function testUColorLegacyContracts(): void
{
    testSame([255, 100, 50], UColor::rgb(255, 100, 50)->toRgb());
    testSame([255, 0, 50], UColor::rgb(300, -10, 50)->toRgb());
    foreach ([['#FF6432', [255, 100, 50]], ['FF6432', [255, 100, 50]], ['#F00', [255, 0, 0]], ['F00', [255, 0, 0]], ['ff6432', [255, 100, 50]], ['#000', [0, 0, 0]], ['fff', [255, 255, 255]]] as [$hex, $rgb]) {
        testSame($rgb, UColor::hex($hex)->toRgb());
    }
    testThrows(InvalidArgumentException::class, static fn () => UColor::hex('GGG'));
    testThrows(InvalidArgumentException::class, static fn () => UColor::hex('#12345'));
    UColor::forceMode(ColorMode::TRUE_COLOR);
    testSame("\033[38;2;255;0;0m", UColor::rgb(255, 0, 0)->fg());
    testSame("\033[48;2;255;0;0m", UColor::rgb(255, 0, 0)->bg());
    testSame("\033[38;2;255;0;0mX\033[0m", UColor::rgb(255, 0, 0)->wrap('X'));
    testSame("\033[48;2;255;0;0mX\033[0m", UColor::rgb(255, 0, 0)->wrapBg('X'));
    testSame("\033[0m", UColor::reset());
    testSame('Hello', UColor::strip("\033[31mHello\033[0m"));
    testSame(null, UColor::strip(null));
    testSame('Hello', UColor::strip('Hello'));
    UColor::forceMode(ColorMode::NONE);
    testSame('Hello', UColor::rgb(255, 0, 0)->bold()->underline()->wrap('Hello'));
    testSame('UColor(r=255, g=100, b=50)', UColor::rgb(255, 100, 50)->toString());
    testSame(UColor::rgb(255, 100, 50)->hashCode(), UColor::hex('#FF6432')->hashCode());
}

$phpSuites = [
    'color-conversion' => 'testColorConversionContracts',
    'color-features' => 'testColorFeatures',
    'conversions' => 'testConversions',
    'css-parser' => 'testCssParserCoverage',
    'hsl' => 'testHslContracts',
    'oklch' => 'testOklchContracts',
    'styles' => 'testStyleContracts',
    'styled-color' => 'testStyledColorContracts',
    'terminal-color' => 'testTerminalColorContracts',
    'terminal-palette' => 'testTerminalPaletteContracts',
    'terminal-text' => 'testTerminalTextContracts',
    'ucolor-api' => 'testUColorApiContracts',
    'ucolor-legacy' => 'testUColorLegacyContracts',
];

$javaCases = require __DIR__ . '/java_cases.php';
$javaTestDirectory = dirname(__DIR__, 2) . '/src/test/java/ucolor';
$discoveredCases = [];
foreach (glob($javaTestDirectory . '/*.java') ?: [] as $source) {
    $contents = file_get_contents($source);
    if ($contents === false) {
        throw new RuntimeException('Could not read Java test source: ' . $source);
    }
    preg_match_all('/@Test\s+void\s+(\w+)\s*\(/', $contents, $matches);
    foreach ($matches[1] as $method) {
        $discoveredCases[] = basename($source, '.java') . '.' . $method;
    }
}
$sortedExpected = $javaCases;
$sortedDiscovered = $discoveredCases;
sort($sortedExpected);
sort($sortedDiscovered);
testSame(148, count($javaCases), 'PHP inventory count');
testSame($sortedExpected, $sortedDiscovered, 'PHP and Java @Test inventories');

$javaParityCases = require __DIR__ . '/parity_cases.php';
$sortedMappedCases = array_keys($javaParityCases);
sort($sortedMappedCases);
testSame(148, count($javaParityCases), 'One PHP parity callback per Java @Test');
testSame($sortedExpected, $sortedMappedCases, 'PHP parity callbacks and Java @Test inventory');

$javaFailures = [];
$javaPassed = 0;
foreach ($javaCases as $case) {
    UColor::forceMode(ColorMode::TRUE_COLOR);
    UColor::resetTerminalPalette();
    try {
        $javaParityCases[$case]();
        $javaPassed++;
    } catch (Throwable $exception) {
        $javaFailures[$case] = $exception::class . ': ' . $exception->getMessage();
    } finally {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        UColor::resetTerminalPalette();
    }
}

$phpFailures = [];
$phpPassed = 0;
foreach ($phpSuites as $suite => $function) {
    if (!function_exists($function)) {
        $phpFailures[$suite] = 'PHP contract suite function is missing: ' . $function;
        continue;
    }
    UColor::forceMode(ColorMode::TRUE_COLOR);
    UColor::resetTerminalPalette();
    try {
        $function();
        $phpPassed++;
    } catch (Throwable $exception) {
        $phpFailures[$suite] = $exception::class . ': ' . $exception->getMessage();
    } finally {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        UColor::resetTerminalPalette();
    }
}

if ($javaFailures !== [] || $phpFailures !== []) {
    fwrite(STDERR, sprintf("Java parity: %d/%d cases; PHP suites: %d/%d passed.\n", $javaPassed, count($javaCases), $phpPassed, count($phpSuites)));
    foreach ($javaFailures as $case => $message) {
        fwrite(STDERR, 'FAIL Java ' . $case . ': ' . $message . PHP_EOL);
    }
    foreach ($phpFailures as $suite => $message) {
        fwrite(STDERR, 'FAIL PHP ' . $suite . ': ' . $message . PHP_EOL);
    }
    exit(1);
}

printf("PHP parity passed: %d/148 Java @Test cases; PHP contract suites passed: %d/%d.\n", $javaPassed, $phpPassed, count($phpSuites));
