<?php

declare(strict_types=1);

use UColor\ColorConvert;
use UColor\ColorMode;
use UColor\CssColors;
use UColor\LinearSRGBColorSpace;
use UColor\SRGBColorSpace;
use UColor\TerminalPalette;
use UColor\UColor;
use UColor\XYZD50ColorSpace;

/**
 * One focused PHP contract callback per Java JUnit @Test identifier.
 * PHP-specific adaptations are called out in php/README.md (notably ICC APIs).
 * @return array<string, Closure(): void>
 */
return [
    'ColorConversionContractTest.sRgbPrimaryAndWhitePointsMatchTheD65ReferenceMatrix' => static function (): void {
        testSame([0.0, 0.0, 0.0], UColor::rgb(0, 0, 0)->toXyzD65());
        testNear([0.4123907993, 0.2126390059, 0.0193308187], UColor::rgb(255, 0, 0)->toXyzD65(), 1.0e-10);
        testNear([0.9504559271, 1.0000000001, 1.0890577509], UColor::rgb(255, 255, 255)->toXyzD65(), 1.0e-9);
        testNear([1.0, 0.0, 0.0], UColor::rgb(255, 0, 0)->toSrgb(), 1.0e-9);
        testNear([1.0, 1.0, 1.0], UColor::rgb(255, 255, 255)->toSrgb(), 1.0e-9);
    },
    'ColorConversionContractTest.deterministicSamplesRoundTripAcrossTheRgbTransferCurves' => static function (): void {
        foreach ([[0.02, 0.25, 0.96], [0.4, 0.7, 0.15], [0.98, 0.13, 0.61], [0.21, 0.82, 0.47]] as $sample) {
            $srgb = UColor::srgb(...$sample);
            testNear($sample, $srgb->toSrgb(), 2.0e-7, 'sRGB');
            testNear($sample, UColor::linearSrgb(...$srgb->toLinearSrgb())->toSrgb(), 2.0e-7, 'linear sRGB');
            testNear($sample, UColor::displayP3(...$sample)->toDisplayP3(), 2.0e-6, 'Display-P3');
            testNear($sample, UColor::linearDisplayP3(...$sample)->toLinearDisplayP3(), 2.0e-6, 'linear Display-P3');
            testNear($sample, UColor::a98Rgb(...$sample)->toA98Rgb(), 4.0e-5, 'A98-RGB');
            testNear($sample, UColor::rec2020(...$sample)->toRec2020(), 4.0e-5, 'Rec. 2020');
            testNear($sample, UColor::proPhotoRgb(...$sample)->toProPhotoRgb(), 4.0e-5, 'ProPhoto RGB');
        }
    },
    'ColorConversionContractTest.extendedAndNegativeCoordinatesArePreservedByMathematicalProfiles' => static function (): void {
        testNear([1.2, -0.1, 0.5], UColor::srgb(1.2, -0.1, 0.5)->toSrgb(), 2.0e-7);
        testNear([1.2, -0.1, 0.5], UColor::linearSrgb(1.2, -0.1, 0.5)->toLinearSrgb(), 2.0e-7);
        testNear([-0.2, 0.3, 1.1], UColor::displayP3(-0.2, 0.3, 1.1)->toDisplayP3(), 2.0e-6);
        testNear([-0.1, 0.7, 1.1], UColor::a98Rgb(-0.1, 0.7, 1.1)->toA98Rgb(), 4.0e-5);
        testNear([-0.1, 0.7, 1.1], UColor::rec2020(-0.1, 0.7, 1.1)->toRec2020(), 4.0e-5);
        testNear([-0.05, 0.3, 1.2], UColor::proPhotoRgb(-0.05, 0.3, 1.2)->toProPhotoRgb(), 4.0e-5);
        $p3 = UColor::displayP3(1.2, -0.1, 0.5);
        testTrue($p3->toSrgb()[0] > 1.0 || $p3->toSrgb()[1] < 0.0);
        testTrue($p3->toRgb()[0] >= 0 && $p3->toRgb()[0] <= 255);
    },
    'ColorConversionContractTest.d50D65LabLchOklabAndOklchRoundTripInDoublePrecision' => static function (): void {
        foreach ([[0.0, 0.0, 0.0], [0.2, 0.3, 0.4], [0.95, 0.12, 0.76], [1.0, 1.0, 1.0]] as $xyz) {
            $color = UColor::xyzD65(...$xyz);
            testSame($xyz, $color->toXyzD65());
            testNear($xyz, UColor::xyzD50(...$color->toXyzD50())->toXyzD65(), 3.0e-6, 'D50/D65');
            $lab = $color->toLab();
            testNear($lab, UColor::lab(...$lab)->toLab(), 2.0e-4, 'Lab');
            $lch = $color->toLch();
            testNear(array_slice($lch, 0, 2), array_slice(UColor::lch(...$lch)->toLch(), 0, 2), 2.0e-4, 'LCH');
            $oklab = $color->toOklab();
            testNear($oklab, UColor::oklab(...$oklab)->toOklab(), 2.0e-6, 'OKLab');
            $oklch = $color->toOklch();
            testNear(array_slice($oklch, 0, 2), array_slice(UColor::oklch(...$oklch)->toOklch(), 0, 2), 2.0e-6, 'OKLCH');
        }
    },
    'ColorConversionContractTest.hslAndCmykOperationsHavePredictableRoundTripsAndEdges' => static function (): void {
        $hsl = UColor::hsl(210, 72, 48);
        testNear([210, 72, 48], $hsl->toHsl(), 2.0e-6);
        testSame([0.0, 0.0, 0.0, 100.0], UColor::rgb(0, 0, 0)->toCmyk());
        testNear([0.0, 100.0, 100.0, 0.0], UColor::rgb(255, 0, 0)->toCmyk(), 1.0e-8);
        testNear([100.0, 0.0, 100.0, 0.0], UColor::rgb(0, 255, 0)->toCmyk(), 1.0e-8);
        testNear([100.0, 100.0, 0.0, 0.0], UColor::rgb(0, 0, 255)->toCmyk(), 1.0e-8);
        testSame([0, 0, 0], UColor::cmyk(50, 50, 50, 100)->toRgb());
        testSame([255, 255, 255], UColor::cmyk(0, 0, 0, 0)->toRgb());
        testSame([0, 128, 255], UColor::cmyk(100, 50, 0, 0)->toRgb());
    },
    'ColorConversionContractTest.alphaIsFullPrecisionClampedAndKeptByColorOperations' => static function (): void {
        $alpha = 0.123456789123;
        $color = UColor::displayP3(0.2, 0.4, 0.6, $alpha);
        testSame($alpha, $color->alpha());
        testSame(31, $color->toRgba()[3]);
        testSame(0.0, UColor::xyzD65(0.2, 0.3, 0.4, -3.0)->alpha());
        testSame(1.0, UColor::xyzD65(0.2, 0.3, 0.4, 3.0)->alpha());
        testSame($alpha, $color->lighten(0.1)->alpha());
        testSame($alpha, $color->darken(0.1)->alpha());
        testSame($alpha, $color->saturate(0.05)->alpha());
        $background = UColor::rgba(10, 20, 30, 100);
        testNear(1.0 - (1.0 - $alpha) * (1.0 - $background->alpha()), $color->compositeOn($background)->alpha(), 1.0e-15);
        testNear(($alpha + $background->alpha()) / 2.0, $color->mix($background, 0.5)->alpha(), 1.0e-15);
    },
    'ColorConversionContractTest.nonFiniteFactoryAndTransformationInputsAreRejected' => static function (): void {
        $nan = NAN;
        $inf = INF;
        foreach ([
            static fn () => UColor::srgb($nan, 0, 0), static fn () => UColor::linearSrgb(0, $inf, 0),
            static fn () => UColor::hsl($nan, 50, 50), static fn () => UColor::hwb(0, 50, $inf),
            static fn () => UColor::displayP3($nan, 0, 0), static fn () => UColor::linearDisplayP3(0, $inf, 0),
            static fn () => UColor::a98Rgb(0, 0, $nan), static fn () => UColor::rec2020(0, $inf, 0),
            static fn () => UColor::proPhotoRgb($nan, 0, 0), static fn () => UColor::xyzD65(0, $nan, 0),
            static fn () => UColor::xyzD50(0, 0, $inf), static fn () => UColor::lab($nan, 0, 0),
            static fn () => UColor::lch(50, $inf, 0), static fn () => UColor::oklab(0.5, 0, $nan),
            static fn () => UColor::oklch(0.5, $inf, 0), static fn () => UColor::cmyk(0, 0, $nan, 0),
            static fn () => UColor::srgb(0, 0, 0, $nan),
        ] as $factory) {
            testThrows(InvalidArgumentException::class, $factory);
        }
        testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->mix(UColor::rgb(4, 5, 6), NAN));
        testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->lighten(INF));
    },
    'ColorConversionContractTest.jdkColorSpacesAndIccProfilesRoundTripThroughTheD50ConnectionSpace' => static function (): void {
        foreach ([new SRGBColorSpace(), new LinearSRGBColorSpace(), new XYZD50ColorSpace(), new TestGraySpace()] as $space) {
            $original = UColor::rgb(73, 126, 201);
            $native = $original->toColorSpace($space);
            testSame($space->numComponents(), count($native));
            $roundTrip = UColor::fromColorSpace($space, $native, 0.37);
            testNear($native, $roundTrip->toColorSpace($space), 3.0e-3, $space->name());
            testSame(0.37, $roundTrip->alpha());
        }
        $space = new TestCmykSpace();
        $red = UColor::cmyk(0, 100, 100, 0, $space);
        testRgbNear([255, 0, 0], $red->toRgb(), 1);
        testNear([0, 100, 100, 0], UColor::rgb(255, 0, 0)->toCmyk($space), 2.0e-3);
    },
    'ColorConversionContractTest.invalidJdkColorSpaceAndIccInputsAreRejectedBeforeConversion' => static function (): void {
        $space = new SRGBColorSpace();
        testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace($space, [0.2, 0.4]));
        testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace($space, [0.2, NAN, 0.4]));
        testThrows(TypeError::class, static fn () => UColor::fromColorSpace(null, [0.2, 0.4, 0.6]));
        testThrows(TypeError::class, static fn () => UColor::rgb(1, 2, 3)->toColorSpace(null));
        testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace(new TestBrokenSpace([0, 1], [0, 0, 0]), [0, 0, 0]));
        testThrows(InvalidArgumentException::class, static fn () => UColor::fromColorSpace(new TestBrokenSpace([NAN, 0, 0], [0, 0, 0]), [0, 0, 0]));
        testThrows(InvalidArgumentException::class, static fn () => UColor::rgb(1, 2, 3)->toColorSpace(new TestBrokenSpace([0, 0, 0], [0, INF, 0])));
        testThrows(InvalidArgumentException::class, static fn () => UColor::cmyk(0, 100, 100, 0, new SRGBColorSpace()));
    },

    'ColorFeaturesTest.rgbaAndAlphaHexRoundTrip' => static function (): void {
        $color = UColor::hex('#F008');
        testSame([255, 0, 0, 136], $color->toRgba());
        testSame('#FF000088', $color->toHexWithAlpha());
        testSame($color->toRgba(), UColor::hex($color->toHexWithAlpha())->toRgba());
        testSame('#FF0000', $color->toHex());
    },
    'ColorFeaturesTest.rgbaClampsAndAlphaParticipatesInEquality' => static function (): void {
        testSame([255, 0, 50, 255], UColor::rgba(300, -1, 50, 300)->toRgba());
        testTrue(!UColor::rgb(1, 2, 3)->equals(UColor::rgba(1, 2, 3, 254)));
    },
    'ColorFeaturesTest.transparentCssKeywordAndHexAreSupported' => static function (): void {
        testSame([0, 0, 0, 0], UColor::css('transparent')->toRgba());
        testSame([17, 34, 51, 128], UColor::hex('#11223380')->toRgba());
    },
    'ColorFeaturesTest.alphaMustBeCompositedBeforePlainTerminalOutput' => static function (): void {
        $translucent = UColor::rgba(255, 0, 0, 128);
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testThrows(LogicException::class, static fn () => $translucent->fg());
        testThrows(LogicException::class, static fn () => $translucent->wrap('text'));
        UColor::forceMode(ColorMode::NONE);
        testSame('text', $translucent->wrap('text'));
    },
    'ColorFeaturesTest.compositeUsesLinearLightAndCanStyleAgainstAnExplicitBackground' => static function (): void {
        $translucent = UColor::rgba(255, 0, 0, 128);
        $white = UColor::rgb(255, 255, 255);
        testSame([255, 187, 187, 255], $translucent->compositeOn($white)->toRgba());
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $styled = $translucent->on($white)->wrap('X');
        testTrue(str_contains($styled, "\033[38;2;255;187;187m"));
        testTrue(str_contains($styled, "\033[48;2;255;255;255m"));
    },
    'ColorFeaturesTest.cmykConversionsRoundTripPrimaryColorsAndBlack' => static function (): void {
        testSame([255, 0, 0], UColor::cmyk(0, 100, 100, 0)->toRgb());
        testSame([0, 0, 0], UColor::cmyk(0, 0, 0, 100)->toRgb());
        testNear([0, 100, 100, 0], UColor::rgb(255, 0, 0)->toCmyk(), 1.0e-9);
        testSame([0, 128, 255], UColor::cmyk(100, 50, 0, 0)->toRgb());
    },
    'ColorFeaturesTest.displayP3ConvertsToAndFromSrgb' => static function (): void {
        testSame([255, 0, 0], UColor::displayP3(1, 0, 0)->toRgb());
        testSame([0, 255, 0], UColor::displayP3(0, 1, 0)->toRgb());
        $color = UColor::rgb(64, 128, 192);
        testRgbNear([64, 128, 192], UColor::displayP3(...$color->toDisplayP3())->toRgb(), 1);
    },
    'ColorFeaturesTest.colorMixingAndPaletteHelpersWork' => static function (): void {
        $red = UColor::css('red');
        $blue = UColor::css('blue');
        testTrue($red->equals($red->mix($blue, 0.0)));
        testTrue($blue->equals($red->mix($blue, 1.0)));
        testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, 1.1));
        $gradient = UColor::gradient($red, $blue, 5);
        testSame(5, count($gradient));
        testTrue($red->equals($gradient[0]));
        testTrue($blue->equals($gradient[4]));
        testSame(7, count(UColor::rainbow(7)));
    },
    'ColorFeaturesTest.lightnessAndChromaUtilitiesUseOklch' => static function (): void {
        $color = UColor::rgb(120, 100, 80);
        testTrue($color->lighten(0.1)->toOklch()[0] > $color->toOklch()[0]);
        testTrue($color->darken(0.1)->toOklch()[0] < $color->toOklch()[0]);
        testTrue($color->saturate(0.05)->toOklch()[1] > $color->toOklch()[1]);
    },
    'ColorFeaturesTest.wcagContrastAndBestTextColorAreAvailableForOpaqueColors' => static function (): void {
        $black = UColor::rgb(0, 0, 0);
        $white = UColor::rgb(255, 255, 255);
        testSame(21.0, $black->contrastRatio($white));
        testTrue($white->bestTextColor()->equals($black));
        testTrue($black->bestTextColor()->equals($white));
        testThrows(LogicException::class, static fn () => UColor::rgba(255, 255, 255, 128)->relativeLuminance());
    },

    'ConversionTest.rgbToHexAndBack' => static function (): void {
        $color = UColor::rgb(255, 100, 50);
        testSame('#FF6432', $color->toHex());
        testSame($color->toRgb(), UColor::hex($color->toHex())->toRgb());
    },
    'ConversionTest.hexToRgb' => static function (): void {
        testSame([255, 100, 50], UColor::hex('#FF6432')->toRgb());
    },
    'ConversionTest.hexShorthandToRgb' => static function (): void {
        testSame([255, 0, 0], UColor::hex('#F00')->toRgb());
    },
    'ConversionTest.rgbToHslRoundTrip' => static function (): void {
        $rgb = [173, 216, 230];
        testRgbNear($rgb, UColor::hsl(...UColor::rgb(...$rgb)->toHsl())->toRgb(), 1);
    },
    'ConversionTest.oklchRoundTrip' => static function (): void {
        $rgb = [255, 100, 50];
        testRgbNear($rgb, UColor::oklch(...UColor::rgb(...$rgb)->toOklch())->toRgb(), 2);
    },
    'ConversionTest.cssToAllFormats' => static function (): void {
        $color = UColor::css('coral');
        testSame([255, 127, 80], $color->toRgb());
        testSame('#FF7F50', $color->toHex());
        testSame(3, count($color->toHsl()));
        testSame(3, count($color->toOklch()));
    },

    'CssColorParserCoverageTest.entireCssNamedColorCatalogMatchesTheStandardRgbValues' => static function (): void {
        testSame(148, CssColors::size());
        foreach (CssColors::names() as $name) {
            testSame(CssColors::get($name), UColor::css($name)->toRgb(), 'named color ' . $name);
        }
    },
    'CssColorParserCoverageTest.aliasesAndTransparentAreDistinctFromTheNamedColorCatalog' => static function (): void {
        testSame(UColor::css('aqua'), UColor::css('cyan'));
        testSame(UColor::css('fuchsia'), UColor::css('magenta'));
        testTrue(!in_array('transparent', CssColors::names(), true));
        testSame([0, 0, 0, 0], UColor::css('transparent')->toRgba());
    },
    'CssColorParserCoverageTest.hexAndRgbSyntaxAcceptsCssFormsAndPreservesFractionalChannels' => static function (): void {
        testSame([170, 187, 204, 221], UColor::css('#abcd')->toRgba());
        testSame([255, 0, 128, 128], UColor::css('rgb(255 0 128 / 50%)')->toRgba());
        testSame([0, 255, 0, 64], UColor::css('rgba(0, 255, 0, 0.25)')->toRgba());
        testNear([0.5, 10.25 / 255.0, 20.5 / 255.0], UColor::css('rgb(127.5 10.25 20.5 / 10%)')->toSrgb(), 1.0e-8);
    },
    'CssColorParserCoverageTest.rgbChannelsAndAlphaUseTheirSpecifiedClampingRules' => static function (): void {
        testSame([0, 255, 255, 255], UColor::css('rgb(-10 300 999 / 150%)')->toRgba());
        testSame(0.0, UColor::css('rgb(1 0 0 / -20%)')->alpha());
        testSame(1.0, UColor::css('rgb(1 0 0 / 1.2)')->alpha());
    },
    'CssColorParserCoverageTest.hslAndHwbSupportAngleUnitsPercentagesAlphaAndBoundaryBehavior' => static function (): void {
        testSame([0, 255, 255], UColor::css('hsl(180deg 100% 50%)')->toRgb());
        testSame([0, 255, 255], UColor::css('hsl(200grad 100% 50%)')->toRgb());
        testRgbNear([0, 255, 255], UColor::css('hsl(0.5turn 100% 50%)')->toRgb(), 1);
        testSame([255, 0, 0, 128], UColor::css('hsla(-360 100% 50% / 50%)')->toRgba());
        testSame([255, 255, 255], UColor::css('hwb(0 100% 0%)')->toRgb());
        testNear([0.8, 0.2, 0.2], UColor::css('hwb(0 20% 20%)')->toSrgb(), 1.0e-8);
    },
    'CssColorParserCoverageTest.labLchOklabAndOklchPreserveTheirNativeCoordinates' => static function (): void {
        testNear([50, 0, 0], UColor::css('lab(50 0 0)')->toLab(), 1.0e-4);
        testNear([50, 20], array_slice(UColor::css('lch(50 20 180deg)')->toLch(), 0, 2), 1.0e-3);
        testNear([0.5, 0.04, -0.04], UColor::css('oklab(50% 10% -10%)')->toOklab(), 2.0e-6);
        testNear([0.7, 0.1], array_slice(UColor::css('oklch(70% 0.1 40)')->toOklch(), 0, 2), 2.0e-5);
    },
    'CssColorParserCoverageTest.colorFunctionCoversEverySupportedProfileAndAlphaNotation' => static function (): void {
        testNear([0.2, 0.3, 0.4], UColor::css('color(srgb 0.2 0.3 0.4)')->toSrgb(), 2.0e-6);
        testNear([0.5, 0.25, 0.125], UColor::css('color(srgb-linear 0.5 0.25 0.125)')->toLinearSrgb(), 2.0e-6);
        testNear([0.2, 0.3, 0.4], UColor::css('color(display-p3 0.2 0.3 0.4)')->toDisplayP3(), 2.0e-6);
        testNear([0.2, 0.3, 0.4], UColor::css('color(a98-rgb 0.2 0.3 0.4)')->toA98Rgb(), 2.0e-5);
        testNear([0.2, 0.3, 0.4], UColor::css('color(rec2020 0.2 0.3 0.4)')->toRec2020(), 2.0e-5);
        testNear([0.2, 0.3, 0.4], UColor::css('color(prophoto-rgb 0.2 0.3 0.4)')->toProPhotoRgb(), 2.0e-5);
        testSame(0.5, UColor::css('color(display-p3 1 0 0 / 50%)')->alpha());
        testNear([0.25, 0.5, 0.75], UColor::css('color(xyz 0.25 0.5 0.75)')->toXyzD65(), 0.0);
        testNear([0.25, 0.5, 0.75], UColor::css('color(xyz-d50 0.25 0.5 0.75)')->toXyzD50(), 2.0e-6);
    },
    'CssColorParserCoverageTest.malformedAndUnsupportedCssInputsFailExplicitly' => static function (): void {
        foreach ([
            '', '   ', 'notacolor', 'currentColor', '#12', '#ggg', '#12345', 'rgb(1 2)',
            'rgb(1 2 3 / 0.2 / 0.3)', 'rgb(1 two 3)', 'rgb(1 NaN 3)', 'hsl(20% 50% 50%)',
            'lab(50 0)', 'lch(50 -1 20)', 'oklch(0.5 -0.1 20)', 'color(unknown-space 0 0 0)',
            'unsupported(1 2 3)',
        ] as $invalid) {
            testThrows(InvalidArgumentException::class, static fn () => UColor::css($invalid));
        }
        testThrows(TypeError::class, static fn () => UColor::css(null));
    },

    'CssColorsTest.colorCount' => static fn () => testSame(148, CssColors::size()),
    'CssColorsTest.red' => static fn () => testSame([255, 0, 0], UColor::css('red')->toRgb()),
    'CssColorsTest.blue' => static fn () => testSame([0, 0, 255], UColor::css('blue')->toRgb()),
    'CssColorsTest.lime' => static fn () => testSame([0, 255, 0], UColor::css('lime')->toRgb()),
    'CssColorsTest.coral' => static fn () => testSame([255, 127, 80], UColor::css('coral')->toRgb()),
    'CssColorsTest.rebeccapurple' => static fn () => testSame([102, 51, 153], UColor::css('rebeccapurple')->toRgb()),
    'CssColorsTest.black' => static fn () => testSame([0, 0, 0], UColor::css('black')->toRgb()),
    'CssColorsTest.white' => static fn () => testSame([255, 255, 255], UColor::css('white')->toRgb()),
    'CssColorsTest.midnightblue' => static fn () => testSame([25, 25, 112], UColor::css('midnightblue')->toRgb()),
    'CssColorsTest.gold' => static fn () => testSame([255, 215, 0], UColor::css('gold')->toRgb()),
    'CssColorsTest.teal' => static fn () => testSame([0, 128, 128], UColor::css('teal')->toRgb()),
    'CssColorsTest.caseInsensitive' => static function (): void {
        testSame(UColor::css('coral'), UColor::css('CORAL'));
        testSame(UColor::css('coral'), UColor::css('Coral'));
    },
    'CssColorsTest.unknownColorThrows' => static fn () => testThrows(InvalidArgumentException::class, static fn () => UColor::css('blurple')),
    'CssColorsTest.unknownColorMessage' => static function (): void {
        try {
            CssColors::get('pasunecouleur');
        } catch (InvalidArgumentException $exception) {
            testSame('Unknown CSS color: pasunecouleur', $exception->getMessage());
            return;
        }
        throw new RuntimeException('Expected unknown CSS color to throw');
    },

    'ExpandedColorSupportTest.displayP3ValuesSurviveAnSrgbPreview' => static function (): void {
        $green = UColor::displayP3(0, 1, 0);
        testSame([0, 255, 0], $green->toRgb());
        testTrue(!$green->equals(UColor::rgb(0, 255, 0)));
        testNear([0, 1, 0], $green->toDisplayP3(), 1.0e-6);
        $parsed = UColor::css('color(display-p3 1 0 0)');
        testNear([1, 0, 0], $parsed->toDisplayP3(), 1.0e-6);
        testTrue(!$parsed->equals(UColor::rgb(255, 0, 0)));
    },
    'ExpandedColorSupportTest.cssColorFunctionsSupportModernSeparatorsAndAlpha' => static function (): void {
        testSame([255, 0, 128, 128], UColor::css('rgb(255 0 128 / 50%)')->toRgba());
        testSame([0, 255, 0, 64], UColor::css('rgba(0, 255, 0, 0.25)')->toRgba());
        testSame([0, 255, 0], UColor::css('hsl(120deg 100% 50%)')->toRgb());
        $oklch = UColor::css('oklch(70% 0.1 40 / 50%)');
        testSame(128, $oklch->toRgba()[3]);
        testSame(0.5, $oklch->alpha());
        testNear([0.7, 0.1], array_slice($oklch->toOklch(), 0, 2), 1.0e-6);
    },
    'ExpandedColorSupportTest.extendedRgbChannelsAndAlphaRemainUnquantized' => static function (): void {
        $extended = UColor::srgb(1.2, -0.1, 0.5, 0.123456789);
        testNear([1.2, -0.1, 0.5], $extended->toSrgb(), 1.0e-7);
        testSame(0.123456789, $extended->alpha());
        testSame(31, $extended->toRgba()[3]);
        testTrue(!$extended->equals(UColor::srgb(1.2, -0.1, 0.5, 0.12345678)));
        testTrue(UColor::srgb(1, 0, 0, 0.999)->toRgba()[3] === 255);
    },
    'ExpandedColorSupportTest.rgbProfilesAndXyzRoundTripWithoutGamutClipping' => static function (): void {
        testNear([1.2, -0.1, 0.5], UColor::linearSrgb(1.2, -0.1, 0.5)->toLinearSrgb(), 1.0e-7);
        testNear([0.2, 0.3, 0.4], UColor::linearDisplayP3(0.2, 0.3, 0.4)->toLinearDisplayP3(), 1.0e-7);
        testNear([-0.1, 0.7, 1.1], UColor::a98Rgb(-0.1, 0.7, 1.1)->toA98Rgb(), 1.0e-6);
        testNear([0.012, 0.05, 0.4], UColor::rec2020(0.012, 0.05, 0.4)->toRec2020(), 1.0e-6);
        testNear([-0.05, 0.3, 1.2], UColor::proPhotoRgb(-0.05, 0.3, 1.2)->toProPhotoRgb(), 1.0e-6);
        testNear([0.25, 0.5, 0.75], UColor::xyzD50(0.25, 0.5, 0.75)->toXyzD50(), 1.0e-7);
    },
    'ExpandedColorSupportTest.profileConversionsAreAvailableThroughTheJdkColorSpaceApi' => static function (): void {
        $space = new SRGBColorSpace();
        $color = UColor::rgb(128, 64, 32);
        $native = $color->toColorSpace($space);
        testNear($color->toSrgb(), $native, 1.0e-7);
        testNear($color->toSrgb(), UColor::fromColorSpace($space, $native)->toSrgb(), 2.0e-6);
    },
    'ExpandedColorSupportTest.cssColorProfilesAndCieLabRoundTrip' => static function (): void {
        $color = UColor::css('color(display-p3 0.2 0.3 0.4)');
        testNear([0.2, 0.3, 0.4], $color->toDisplayP3(), 2.0e-6);
        $lab = UColor::css('lab(50 20 -30 / 25%)');
        testNear([50, 20, -30], $lab->toLab(), 1.0e-3);
        testSame(0.25, $lab->alpha());
        testNear([50, 20], array_slice(UColor::css('lch(50 20 180)')->toLch(), 0, 2), 1.0e-3);
    },
    'ExpandedColorSupportTest.cmykIccOverloadsRejectNonCmykProfilesClearly' => static function (): void {
        testThrows(InvalidArgumentException::class, static fn () => UColor::cmyk(0, 100, 100, 0, new SRGBColorSpace()));
    },
    'ExpandedColorSupportTest.customTerminalPalettesAreSupportedAndCopied' => static function (): void {
        $colors16 = array_fill(0, 16, [0, 0, 0]);
        $colors256 = array_fill(0, 256, [0, 0, 0]);
        $colors16[1] = [255, 0, 0];
        $colors256[42] = [255, 0, 0];
        $palette = TerminalPalette::of($colors16, $colors256);
        $colors16[1][0] = 0;
        $colors256[42][0] = 0;
        UColor::setTerminalPalette($palette);
        UColor::forceMode(ColorMode::COLORS_16);
        testSame("\033[31m", UColor::rgb(255, 0, 0)->fg());
        UColor::forceMode(ColorMode::COLORS_256);
        testSame("\033[38;5;42m", UColor::rgb(255, 0, 0)->fg());
    },
    'ExpandedColorSupportTest.stripsControlSequencesAndCalculatesTerminalCellWidths' => static function (): void {
        testSame('plain', UColor::strip("\033[31mplain\033[0m"));
        testSame(9, UColor::visibleLength("\tX"));
        testSame(2, UColor::visibleLength('👩‍💻'));
        testSame(1, UColor::visibleLength("e\u{0301}"));
        testSame(4, UColor::visibleLength('漢字'));
    },
    'ExpandedColorSupportTest.escapesControlInjectionAndGeneratesSafeOsc8Links' => static function (): void {
        testSame("A␀B␍C␛[31mD␡E�F�G", UColor::escapeAnsi("A\000B\rC\033[31mD\177E\u{0080}F\u{009F}G"));
        $url = 'https://example.test/path?q=a%20b';
        $link = UColor::link('open docs', $url);
        testSame("\033]8;;{$url}\033\\open docs\033]8;;\033\\", $link);
        testSame('open docs', UColor::strip($link));
        testThrows(InvalidArgumentException::class, static fn () => UColor::link('text', "https://x\n.test"));
    },

    'HslTest.hslRed' => static fn () => testRgbNear([255, 0, 0], UColor::hsl(0, 100, 50)->toRgb()),
    'HslTest.hslGreen' => static fn () => testRgbNear([0, 255, 0], UColor::hsl(120, 100, 50)->toRgb()),
    'HslTest.hslBlue' => static fn () => testRgbNear([0, 0, 255], UColor::hsl(240, 100, 50)->toRgb()),
    'HslTest.hslWhite' => static fn () => testSame([255, 255, 255], UColor::hsl(0, 0, 100)->toRgb()),
    'HslTest.hslBlack' => static fn () => testSame([0, 0, 0], UColor::hsl(0, 0, 0)->toRgb()),
    'HslTest.hslGray' => static fn () => testRgbNear([128, 128, 128], UColor::hsl(0, 0, 50)->toRgb()),
    'HslTest.hsl360SameAs0' => static fn () => testSame(UColor::hsl(0, 100, 50)->toRgb(), UColor::hsl(360, 100, 50)->toRgb()),
    'HslTest.hslNegativeWraps' => static fn () => testSame(UColor::hsl(330, 100, 50)->toRgb(), UColor::hsl(-30, 100, 50)->toRgb()),
    'HslTest.rgbToHslRed' => static fn () => testNear([0, 100, 50], UColor::rgb(255, 0, 0)->toHsl(), 0.5),
    'HslTest.rgbToHslBlack' => static fn () => testNear([0, 0, 0], UColor::rgb(0, 0, 0)->toHsl(), 0.1),
    'HslTest.rgbToHslWhite' => static fn () => testNear([0, 0, 100], UColor::rgb(255, 255, 255)->toHsl(), 0.1),

    'OklchTest.oklchBlack' => static fn () => testRgbNear([0, 0, 0], UColor::oklch(0, 0, 0)->toRgb()),
    'OklchTest.oklchWhite' => static fn () => testRgbNear([255, 255, 255], UColor::oklch(1, 0, 0)->toRgb()),
    'OklchTest.oklchGrayNoChroma' => static function (): void {
        $gray = UColor::oklch(0.5, 0, 0)->toRgb();
        testTrue(abs($gray[0] - $gray[1]) <= 1 && abs($gray[1] - $gray[2]) <= 1);
    },
    'OklchTest.oklchRoundTrip' => static function (): void {
        $rgb = [255, 100, 50];
        testRgbNear($rgb, UColor::oklch(...UColor::rgb(...$rgb)->toOklch())->toRgb(), 2);
    },
    'OklchTest.oklchRoundTripGreen' => static function (): void {
        $rgb = [0, 200, 100];
        testRgbNear($rgb, UColor::oklch(...UColor::rgb(...$rgb)->toOklch())->toRgb(), 2);
    },
    'OklchTest.oklchRoundTripBlue' => static function (): void {
        $rgb = [50, 50, 200];
        testRgbNear($rgb, UColor::oklch(...UColor::rgb(...$rgb)->toOklch())->toRgb(), 2);
    },
    'OklchTest.rgbToOklchBlack' => static fn () => testNear([0, 0], array_slice(UColor::rgb(0, 0, 0)->toOklch(), 0, 2), 0.01),
    'OklchTest.rgbToOklchWhite' => static fn () => testNear([1, 0], array_slice(UColor::rgb(255, 255, 255)->toOklch(), 0, 2), 0.01),
    'OklchTest.oklchHueCyclic' => static fn () => testSame(UColor::oklch(0.5, 0.15, 140)->toRgb(), UColor::oklch(0.5, 0.15, 500)->toRgb()),

    'StyleTest.boldContainsBoldCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $styled = UColor::rgb(12, 34, 56)->bold();
        testTrue(str_contains($styled->fg(), "\033[1m"));
        testSame($styled->fg() . "text\033[0m", $styled->wrap('text'));
    },
    'StyleTest.italicContainsItalicCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->italic()->fg(), "\033[3m"));
    },
    'StyleTest.underlineContainsCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->underline()->fg(), "\033[4m"));
    },
    'StyleTest.strikethroughContainsCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->strikethrough()->fg(), "\033[9m"));
    },
    'StyleTest.dimContainsCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->dim()->fg(), "\033[2m"));
    },
    'StyleTest.blinkContainsCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->blink()->fg(), "\033[5m"));
    },
    'StyleTest.reverseContainsCode' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(str_contains(UColor::rgb(12, 34, 56)->reverse()->fg(), "\033[7m"));
    },
    'StyleTest.chainingStyles' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(12, 34, 56);
        $chain = $color->bold()->italic()->underline()->strikethrough();
        testTrue(str_starts_with($chain->fg(), "\033[1m\033[3m\033[4m\033[9m"));
        testSame($chain->fg() . 'x' . "\033[0m", $chain->wrap('x'));
    },
    'StyleTest.wrapWithStyle' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(255, 0, 0);
        testSame("\033[1m\033[38;2;255;0;0mhello\033[0m", $color->bold()->wrap('hello'));
    },
    'StyleTest.onBackground' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $background = UColor::css('darkred');
        $styled = UColor::css('white')->on($background);
        testSame($background->bg(), $styled->bg());
        testTrue(str_contains($styled->wrap('X'), $background->bg()));
    },
    'StyleTest.boldOnBackground' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $styled = UColor::css('white')->bold()->on(UColor::css('darkred'));
        testTrue(str_contains($styled->wrap('X'), "\033[1m"));
        testTrue(str_contains($styled->wrap('X'), $styled->bg()));
    },
    'StyleTest.modeNoneStyled' => static function (): void {
        UColor::forceMode(ColorMode::NONE);
        testSame('plain', UColor::rgb(255, 0, 0)->bold()->underline()->wrap('plain'));
        testSame('', UColor::rgb(255, 0, 0)->bold()->fg());
    },
    'StyleTest.printToStream' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(255, 0, 0);
        $stream = fopen('php://temp', 'w+b');
        $color->printTo($stream, 'text');
        rewind($stream);
        testSame($color->wrap('text'), stream_get_contents($stream));
        fclose($stream);
    },
    'StyleTest.styledPrintToStream' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $styled = UColor::rgb(255, 0, 0)->bold();
        $stream = fopen('php://temp', 'w+b');
        $styled->printTo($stream, 'text');
        rewind($stream);
        testSame($styled->wrap('text'), stream_get_contents($stream));
        fclose($stream);
    },

    'StyledColorContractTest.eachTextStyleUsesItsStandardSgrCodeAndCanBeWrapped' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(12, 34, 56);
        foreach (['bold' => 1, 'dim' => 2, 'italic' => 3, 'underline' => 4, 'blink' => 5, 'reverse' => 7, 'strikethrough' => 9] as $method => $code) {
            $styled = $color->{$method}();
            testTrue(str_contains($styled->fg(), "\033[{$code}m"), $method);
            testSame($styled->fg() . 'text' . "\033[0m", $styled->wrap('text'), $method);
        }
    },
    'StyledColorContractTest.styleChainsAreImmutableOrderedAndIdempotent' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(1, 2, 3);
        $single = $color->bold();
        $chain = $single->bold()->italic()->underline()->strikethrough()->italic();
        testSame($color->fg(), UColor::rgb(1, 2, 3)->fg());
        testSame("\033[1m" . $color->fg(), $single->fg());
        testSame("\033[1m\033[3m\033[4m\033[9m" . $color->fg(), $chain->fg());
        testSame("StyledColor(fg=UColor(r=1, g=2, b=3), bg=null, styles=[1, 3, 4, 9])", $chain->toString());
    },
    'StyledColorContractTest.explicitForegroundAndBackgroundComposeWithStylesInSequence' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $foreground = UColor::rgb(1, 2, 3);
        $background = UColor::rgb(0, 0, 255);
        $styled = $foreground->bold()->on($background)->italic();
        testSame("\033[1m\033[3m" . $foreground->fg() . $background->bg(), $styled->fg());
        testSame($background->bg(), $styled->bg());
        testTrue(str_ends_with($styled->wrap('content'), "content\033[0m"));
    },
    'StyledColorContractTest.translucentForegroundIsCompositedOnlyAgainstAnExplicitOpaqueBackground' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $translucent = UColor::rgba(255, 0, 0, 128);
        testThrows(LogicException::class, static fn () => $translucent->bold()->fg());
        testThrows(LogicException::class, static fn () => $translucent->italic()->wrap('x'));
        $white = UColor::rgb(255, 255, 255);
        $styled = $translucent->bold()->on($white)->wrap('x');
        testTrue(str_contains($styled, "\033[38;2;255;187;187m"));
        testTrue(str_contains($styled, $white->bg()));
    },
    'StyledColorContractTest.printHelpersWriteTheSameWrappedTextAndAlwaysRestoreTheOutputStream' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $color = UColor::rgb(1, 2, 3)->bold();
        $stream = fopen('php://temp', 'w+b');
        $color->printTo($stream, 'one');
        rewind($stream);
        testSame($color->wrap('one'), stream_get_contents($stream));
        fclose($stream);
        ob_start();
        try {
            $color->println('two');
            $output = ob_get_contents();
        } finally {
            ob_end_clean();
        }
        testSame($color->wrap('two') . PHP_EOL, $output);
    },
    'StyledColorContractTest.noneModeKeepsStyledAndBackgroundTextPlain' => static function (): void {
        UColor::forceMode(ColorMode::NONE);
        $color = UColor::rgba(255, 0, 0, 128)->bold()->on(UColor::rgb(255, 255, 255));
        testSame('plain', $color->wrap('plain'));
        testSame('', $color->fg());
        testSame('', $color->bg());
    },

    'TerminalColorTest.ansi16UsesValidBrightForegroundAndBackgroundCodes' => static function (): void {
        UColor::forceMode(ColorMode::COLORS_16);
        testSame(9, ColorConvert::rgbTo16(255, 0, 0));
        testSame("\033[91m", UColor::rgb(255, 0, 0)->fg());
        testSame("\033[101m", UColor::rgb(255, 0, 0)->bg());
    },
    'TerminalColorTest.ansi256MappingConsidersGrayscaleRamp' => static function (): void {
        testSame(232, ColorConvert::rgbTo256(8, 8, 8));
        testSame(255, ColorConvert::rgbTo256(238, 238, 238));
    },
    'TerminalColorTest.noColorTakesPrecedenceOverForceColor' => static fn () => testSame(ColorMode::NONE, UColor::detectMode(true, ['NO_COLOR' => '1', 'FORCE_COLOR' => '3'])),
    'TerminalColorTest.forceColorWorksWithoutTtyAndMapsLevels' => static function (): void {
        testSame(ColorMode::NONE, UColor::detectMode(false, ['FORCE_COLOR' => '0']));
        testSame(ColorMode::COLORS_16, UColor::detectMode(false, ['FORCE_COLOR' => '1']));
        testSame(ColorMode::COLORS_256, UColor::detectMode(false, ['FORCE_COLOR' => '2']));
        testSame(ColorMode::TRUE_COLOR, UColor::detectMode(false, ['FORCE_COLOR' => '3']));
    },
    'TerminalColorTest.autoDetectionUsesDeclaredCapabilitiesWithoutGuessingTruecolor' => static function (): void {
        testSame(ColorMode::NONE, UColor::detectMode(false, ['TERM' => 'xterm-256color']));
        testSame(ColorMode::NONE, UColor::detectMode(true, ['TERM' => 'dumb', 'COLORTERM' => 'truecolor']));
        testSame(ColorMode::TRUE_COLOR, UColor::detectMode(true, ['TERM' => 'xterm', 'COLORTERM' => 'TRUECOLOR']));
        testSame(ColorMode::COLORS_256, UColor::detectMode(true, ['TERM' => 'xterm-256color']));
        testSame(ColorMode::COLORS_16, UColor::detectMode(true, ['TERM' => 'xterm']));
    },
    'TerminalColorTest.emptyNoColorDoesNotDisableAndForceModeOverridesDetection' => static function (): void {
        testSame(ColorMode::COLORS_16, UColor::detectMode(true, ['NO_COLOR' => '']));
        UColor::forceMode(ColorMode::NONE);
        testTrue(!UColor::isSupported());
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(UColor::isSupported());
        testTrue(UColor::is24BitSupported());
    },

    'TerminalPaletteContractTest.modeDetectionHonorsNoColorForceLevelsAndTerminalCapabilities' => static function (): void {
        $inputs = [
            [false, [], ColorMode::NONE], [true, [], ColorMode::COLORS_16], [true, ['TERM' => 'dumb'], ColorMode::NONE],
            [true, ['TERM' => 'xterm-256color'], ColorMode::COLORS_256], [true, ['COLORTERM' => '24bit'], ColorMode::TRUE_COLOR],
            [true, ['NO_COLOR' => ' ', 'FORCE_COLOR' => '3'], ColorMode::NONE], [false, ['FORCE_COLOR' => 'unexpected'], ColorMode::TRUE_COLOR],
        ];
        foreach ($inputs as [$tty, $env, $mode]) {
            testSame($mode, UColor::detectMode($tty, $env));
        }
        testSame(7, count($inputs));
    },
    'TerminalPaletteContractTest.forcedModesReportCapabilitiesAndRenderTruecolorSequencesExactly' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testTrue(UColor::isSupported());
        testTrue(UColor::is24BitSupported());
        testSame("\033[38;2;255;0;0m", UColor::rgb(255, 0, 0)->fg());
        testSame("\033[48;2;255;0;0m", UColor::rgb(255, 0, 0)->bg());
        UColor::forceMode(ColorMode::NONE);
        testTrue(!UColor::isSupported());
        testTrue(!UColor::is24BitSupported());
    },
    'TerminalPaletteContractTest.translucentColorsRequireCompositingInEveryColorEmittingModeOnly' => static function (): void {
        $translucent = UColor::rgba(20, 30, 40, 254);
        foreach ([ColorMode::TRUE_COLOR, ColorMode::COLORS_256, ColorMode::COLORS_16] as $mode) {
            UColor::forceMode($mode);
            testThrows(LogicException::class, static fn () => $translucent->fg());
            testThrows(LogicException::class, static fn () => $translucent->wrap('text'));
        }
        UColor::forceMode(ColorMode::NONE);
        testSame('text', $translucent->wrap('text'));
    },
    'TerminalPaletteContractTest.allSixteenCustomAnsiEntriesMapToTheCorrectForegroundAndBackgroundCodes' => static function (): void {
        $colors = [];
        for ($i = 0; $i < 16; $i++) {
            $colors[] = [$i * 17, (15 - $i) * 17, ($i * 37) & 255];
        }
        UColor::setTerminalPalette(TerminalPalette::ansi16($colors));
        UColor::forceMode(ColorMode::COLORS_16);
        foreach ($colors as $i => $rgb) {
            $foreground = $i < 8 ? 30 + $i : 90 + $i - 8;
            $background = $i < 8 ? 40 + $i : 100 + $i - 8;
            testSame("\033[{$foreground}m", UColor::rgb(...$rgb)->fg());
            testSame("\033[{$background}m", UColor::rgb(...$rgb)->bg());
        }
    },
    'TerminalPaletteContractTest.all256CustomEntriesMapToTheirExactForegroundAndBackgroundIndexes' => static function (): void {
        $colors = [];
        for ($i = 0; $i < 256; $i++) {
            $colors[] = [0, 1, $i];
        }
        UColor::setTerminalPalette(TerminalPalette::colors256($colors));
        UColor::forceMode(ColorMode::COLORS_256);
        foreach ($colors as $i => $rgb) {
            testSame("\033[38;5;{$i}m", UColor::rgb(...$rgb)->fg());
            testSame("\033[48;5;{$i}m", UColor::rgb(...$rgb)->bg());
        }
    },
    'TerminalPaletteContractTest.palettesCopyCallerArraysAndRejectInvalidTables' => static function (): void {
        $colors16 = array_fill(0, 16, [0, 0, 0]);
        $colors256 = array_fill(0, 256, [0, 0, 0]);
        $colors16[1] = [255, 0, 0];
        $colors256[42] = [255, 0, 0];
        $palette = TerminalPalette::of($colors16, $colors256);
        $colors16[1][0] = 0;
        $colors256[42][0] = 0;
        UColor::setTerminalPalette($palette);
        UColor::forceMode(ColorMode::COLORS_16);
        testSame("\033[31m", UColor::rgb(255, 0, 0)->fg());
        UColor::forceMode(ColorMode::COLORS_256);
        testSame("\033[38;5;42m", UColor::rgb(255, 0, 0)->fg());
        testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::ansi16(array_fill(0, 15, [0, 0, 0])));
        testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::colors256(array_fill(0, 255, [0, 0, 0])));
        testThrows(InvalidArgumentException::class, static fn () => TerminalPalette::ansi16([[0, 0]] + array_fill(0, 15, [0, 0, 0])));
    },
    'TerminalPaletteContractTest.duplicatePaletteEntriesResolveDeterministicallyToTheFirstIndex' => static function (): void {
        $colors = array_fill(0, 16, [0, 0, 0]);
        $colors[3] = [255, 0, 0];
        $colors[7] = [255, 0, 0];
        UColor::setTerminalPalette(TerminalPalette::ansi16($colors));
        UColor::forceMode(ColorMode::COLORS_16);
        testSame("\033[33m", UColor::rgb(255, 0, 0)->fg());
    },
    'TerminalPaletteContractTest.standardXtermPaletteHasTheExpectedCubeAndGrayscaleRamp' => static function (): void {
        $palette = ColorConvert::standardXterm256Palette();
        testSame(256, count($palette));
        testSame([0, 0, 0], $palette[16]);
        testSame([0, 0, 255], $palette[21]);
        testSame([255, 0, 0], $palette[196]);
        testSame([255, 255, 255], $palette[231]);
        testSame([8, 8, 8], $palette[232]);
        testSame([238, 238, 238], $palette[255]);
    },

    'TerminalTextContractTest.stripRemovesSevenBitAndEightBitEcma48SequenceFamilies' => static function (): void {
        testSame('plain', UColor::strip("\033[31mplain\033[0m"));
        testSame('plain', UColor::strip("\u{009B}31mplain\u{009B}0m"));
        testSame('text', UColor::strip("\033]0;title\007text"));
        testSame('text', UColor::strip("\033]8;;https://example.test\033\\text\033]8;;\033\\"));
        testSame('text', UColor::strip("\033Pdcs payload\033\\text"));
        testSame('designation', UColor::strip("\033(Bdesignation"));
    },
    'TerminalTextContractTest.incompleteSequencesAndStandaloneControlsAreRemovedWithoutLeakingIntroducers' => static function (): void {
        testSame('visible', UColor::strip("visible\033[31"));
        testSame("ABC\n\r\tDE", UColor::strip("A\000B\177C\n\r\tD\u{0085}E"));
    },
    'TerminalTextContractTest.visibleLengthMeasuresCellsForTabsLinesAndCommonUnicodeClusters' => static function (): void {
        foreach ([
            ['', 0], ['hello', 5], ["\tX", 9], ["abcd\t", 8], ["alpha\nlonger", 6],
            ["0123456789\n中", 10], ["e\u{0301}", 1], ['中', 2], ['漢字', 4],
            ["A\u{FE0F}", 2], ['❤️', 2], ['👍🏽', 2], ['👩‍💻', 2], ['👨‍👩‍👧‍👦', 2], ['🇫🇷', 2], ['🇦🇧🇨', 4],
            ["\033[31mred\033[0m", 3],
        ] as [$text, $width]) {
            testSame($width, UColor::visibleLength($text), 'width ' . $text);
        }
    },
    'TerminalTextContractTest.escapeAnsiTurnsUnsafeControlsIntoVisibleCharactersAndPreservesTabAndNewline' => static function (): void {
        testSame("A␀B␍C␛[31mD␡E�F�G", UColor::escapeAnsi("A\000B\rC\033[31mD\177E\u{0080}F\u{009F}G"));
        testSame("line\n\tindent", UColor::escapeAnsi("line\n\tindent"));
    },
    'TerminalTextContractTest.osc8LinksUseSafeTextValidateUrlsAndRespectNoColorMode' => static function (): void {
        $url = 'https://example.test/path?q=a%20b';
        UColor::forceMode(ColorMode::TRUE_COLOR);
        $linked = UColor::link("open\033[31m docs", $url);
        testSame("\033]8;;{$url}\033\\open␛[31m docs\033]8;;\033\\", $linked);
        testSame('open␛[31m docs', UColor::strip($linked));
        UColor::forceMode(ColorMode::NONE);
        testSame('open␛[31m docs', UColor::link("open\033[31m docs", $url));
        testThrows(InvalidArgumentException::class, static fn () => UColor::link('text', "https://x\n.test"));
    },

    'UColorApiContractTest.integerFactoriesClampAndHexAcceptsOnlyTheDocumentedLengths' => static function (): void {
        testSame([0, 255, 17], UColor::rgb(-1, 300, 17)->toRgb());
        testSame([255, 0, 17, 255], UColor::rgba(300, -1, 17, 999)->toRgba());
        foreach (['', '#', '12', '12345', '1234567', '123456789', '##123456', '#12xz56'] as $bad) {
            testThrows(InvalidArgumentException::class, static fn () => UColor::hex($bad));
        }
    },
    'UColorApiContractTest.allDoubleAlphaFactoryFamiliesPreserveAlphaWithoutByteQuantization' => static function (): void {
        $alpha = 0.3141592653589793;
        $values = [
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
        foreach ($values as $color) {
            testSame($alpha, $color->alpha());
        }
        testSame(80, UColor::srgb(0, 0, 0, $alpha)->toRgba()[3]);
    },
    'UColorApiContractTest.conversionArraysAreFreshAndExposeTheDocumentedComponentOrder' => static function (): void {
        $color = UColor::srgb(0.2, 0.4, 0.6, 0.8);
        foreach ([$color->toRgb(), $color->toSrgb(), $color->toLinearSrgb(), $color->toXyzD65(), $color->toXyzD50(),
            $color->toHsl(), $color->toDisplayP3(), $color->toLinearDisplayP3(), $color->toA98Rgb(), $color->toRec2020(),
            $color->toProPhotoRgb(), $color->toOklab(), $color->toOklch(), $color->toLab(), $color->toLch()] as $vector) {
            testSame(3, count($vector));
        }
        testSame(4, count($color->toRgba()));
        testSame(4, count($color->toCmyk()));
        $rgb = $color->toRgb();
        $rgb[0] = -1;
        testSame(51, $color->toRgb()[0]);
        testNear(240.0, UColor::rgb(0, 0, 255)->toHsl()[0], 1.0e-6);
    },
    'UColorApiContractTest.equalityHashingAndStringRepresentationUseTheStoredColorAndAlpha' => static function (): void {
        $first = UColor::rgb(1, 2, 3);
        $same = UColor::srgb(1 / 255.0, 2 / 255.0, 3 / 255.0);
        testTrue($first->equals($same));
        testSame($first->hashCode(), $same->hashCode());
        testSame('UColor(r=1, g=2, b=3)', $first->toString());
        testTrue(!$first->equals(UColor::rgba(1, 2, 3, 254)));
        testTrue(!$first->equals(UColor::rgb(1, 2, 4)));
        testTrue(!UColor::displayP3(0, 1, 0)->equals(UColor::rgb(0, 255, 0)));
        testTrue(str_starts_with(UColor::displayP3(0, 1, 0)->toString(), 'UColor(xyzD65=('));
    },
    'UColorApiContractTest.compositingImplementsAlphaCompositingInLinearLight' => static function (): void {
        $red = UColor::rgb(255, 0, 0);
        $blue = UColor::rgb(0, 0, 255);
        testTrue($red->compositeOn($blue)->equals($red));
        testTrue(UColor::rgba(255, 0, 0, 0)->compositeOn($blue)->equals($blue));
        testSame([255, 187, 187, 255], UColor::rgba(255, 0, 0, 128)->compositeOn(UColor::rgb(255, 255, 255))->toRgba());
        testSame([0, 0, 188, 255], UColor::rgba(0, 0, 255, 128)->compositeOn(UColor::rgb(0, 0, 0))->toRgba());
    },
    'UColorApiContractTest.mixIsOklabInterpolatedAlphaPremultipliedAndValidatesItsAmount' => static function (): void {
        $red = UColor::rgb(255, 0, 0);
        $blue = UColor::rgb(0, 0, 255);
        testTrue($red->mix($blue, 0.0)->equals($red));
        testTrue($red->mix($blue, 1.0)->equals($blue));
        $middle = $red->mix($blue, 0.5);
        $redLab = $red->toOklab();
        $blueLab = $blue->toOklab();
        $expectedMidpoint = array_map(static fn (float $a, float $b): float => ($a + $b) / 2.0, $redLab, $blueLab);
        testNear($expectedMidpoint, $middle->toOklab(), 2.0e-6);
        testTrue(!$middle->equals($red));
        testSame([0, 0, 255, 128], UColor::rgba(255, 0, 0, 0)->mix(UColor::rgba(0, 0, 255, 255), 0.5)->toRgba());
        testSame([0, 0, 0, 0], UColor::rgba(255, 0, 0, 0)->mix(UColor::rgba(0, 255, 0, 0), 0.5)->toRgba());
        testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, -0.01));
        testThrows(InvalidArgumentException::class, static fn () => $red->mix($blue, NAN));
    },
    'UColorApiContractTest.lightnessAndChromaChangesRespectBoundsAndPreserveAlpha' => static function (): void {
        $color = UColor::srgb(0.4, 0.3, 0.2, 0.37);
        $lch = $color->toOklch();
        testTrue($color->lighten(0.1)->toOklch()[0] > $lch[0]);
        testTrue($color->darken(0.1)->toOklch()[0] < $lch[0]);
        testTrue($color->saturate(0.05)->toOklch()[1] > $lch[1]);
        testSame(0.37, $color->lighten(0.1)->alpha());
        testNear(1.0, UColor::rgb(0, 0, 0)->lighten(1.0)->toOklch()[0], 2.0e-6);
        testNear(0.0, UColor::rgb(255, 255, 255)->darken(1.0)->toOklch()[0], 2.0e-6);
        testThrows(InvalidArgumentException::class, static fn () => $color->lighten(-0.01));
        testThrows(InvalidArgumentException::class, static fn () => $color->darken(1.01));
    },
    'UColorApiContractTest.wcagContrastRequiresOpaqueColorsAndSelectsTheHigherContrastText' => static function (): void {
        $black = UColor::rgb(0, 0, 0);
        $white = UColor::rgb(255, 255, 255);
        testSame(21.0, $black->contrastRatio($white));
        testNear(3.9494396480, UColor::rgb(128, 128, 128)->contrastRatio($white), 1.0e-8);
        testTrue($white->bestTextColor()->equals($black));
        testTrue($black->bestTextColor()->equals($white));
        testThrows(LogicException::class, static fn () => UColor::rgba(1, 2, 3, 128)->contrastRatio($white));
    },
    'UColorApiContractTest.gradientsAndRainbowPalettesHaveValidatedImmutableEndpoints' => static function (): void {
        $first = UColor::rgb(12, 34, 56);
        $last = UColor::rgb(210, 180, 90);
        testSame(1, count(UColor::gradient($first, $last, 1)));
        $gradient = UColor::gradient($first, $last, 9);
        testTrue($gradient[0]->equals($first));
        testTrue($gradient[8]->equals($last));
        testSame(24, count(UColor::rainbow(24)));
        testThrows(InvalidArgumentException::class, static fn () => UColor::gradient($first, $last, 0));
        testThrows(InvalidArgumentException::class, static fn () => UColor::rainbow(0));
    },

    'UColorTest.rgbBasic' => static fn () => testSame([255, 100, 50], UColor::rgb(255, 100, 50)->toRgb()),
    'UColorTest.rgbClamping' => static fn () => testSame([255, 0, 50], UColor::rgb(300, -10, 50)->toRgb()),
    'UColorTest.hexFull' => static fn () => testSame([255, 100, 50], UColor::hex('#FF6432')->toRgb()),
    'UColorTest.hexNoHash' => static fn () => testSame([255, 100, 50], UColor::hex('FF6432')->toRgb()),
    'UColorTest.hexShorthand' => static fn () => testSame([255, 0, 0], UColor::hex('#F00')->toRgb()),
    'UColorTest.hexShorthandNoHash' => static fn () => testSame([255, 0, 0], UColor::hex('F00')->toRgb()),
    'UColorTest.hexCaseInsensitive' => static fn () => testSame([255, 100, 50], UColor::hex('ff6432')->toRgb()),
    'UColorTest.hexInvalidChars' => static fn () => testThrows(InvalidArgumentException::class, static fn () => UColor::hex('GGG')),
    'UColorTest.hexInvalidLength' => static fn () => testThrows(InvalidArgumentException::class, static fn () => UColor::hex('#12345')),
    'UColorTest.hexBlackShort' => static fn () => testSame([0, 0, 0], UColor::hex('#000')->toRgb()),
    'UColorTest.hexWhiteShort' => static fn () => testSame([255, 255, 255], UColor::hex('fff')->toRgb()),
    'UColorTest.fgSequence' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testSame("\033[38;2;255;0;0m", UColor::rgb(255, 0, 0)->fg());
    },
    'UColorTest.bgSequence' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testSame("\033[48;2;255;0;0m", UColor::rgb(255, 0, 0)->bg());
    },
    'UColorTest.wrapSequence' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testSame("\033[38;2;255;0;0mX\033[0m", UColor::rgb(255, 0, 0)->wrap('X'));
    },
    'UColorTest.wrapBgSequence' => static function (): void {
        UColor::forceMode(ColorMode::TRUE_COLOR);
        testSame("\033[48;2;255;0;0mX\033[0m", UColor::rgb(255, 0, 0)->wrapBg('X'));
    },
    'UColorTest.reset' => static fn () => testSame("\033[0m", UColor::reset()),
    'UColorTest.stripAnsi' => static fn () => testSame('Hello', UColor::strip("\033[31mHello\033[0m")),
    'UColorTest.stripNull' => static fn () => testSame(null, UColor::strip(null)),
    'UColorTest.stripNoAnsi' => static fn () => testSame('Hello', UColor::strip('Hello')),
    'UColorTest.modeNoneProducesPlainText' => static function (): void {
        UColor::forceMode(ColorMode::NONE);
        $color = UColor::rgb(255, 0, 0);
        testSame('', $color->fg());
        testSame('', $color->bg());
        testSame('Hello', $color->wrap('Hello'));
    },
    'UColorTest.toStringFormat' => static fn () => testSame('UColor(r=255, g=100, b=50)', UColor::rgb(255, 100, 50)->toString()),
    'UColorTest.equalsAndHashCode' => static function (): void {
        $first = UColor::rgb(255, 100, 50);
        $second = UColor::hex('#FF6432');
        testTrue($first->equals($second));
        testSame($first->hashCode(), $second->hashCode());
    },
    'UColorTest.toHex' => static fn () => testSame('#FF6432', UColor::rgb(255, 100, 50)->toHex()),
];
