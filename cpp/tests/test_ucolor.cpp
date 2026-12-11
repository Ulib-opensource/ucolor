#include "ucolor/ucolor.hpp"

#include <algorithm>
#include <cmath>
#include <functional>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {

using ucolor::ColorMode;
using ucolor::ColorSpace;
using ucolor::Components;
using ucolor::Rgb;
using ucolor::UColor;
using ucolor::Xyz;

int failures = 0;

#define CHECK(condition) do { \
    if (!(condition)) { \
        std::cerr << "  assertion failed at " << __FILE__ << ':' << __LINE__ << ": " #condition "\n"; \
        throw std::runtime_error("assertion failed: " #condition); \
    } \
} while (false)

void near(double actual, double expected, double tolerance) {
    if (!std::isfinite(actual) || std::fabs(actual - expected) > tolerance) {
        std::cerr << "  expected " << expected << " +/- " << tolerance << ", got " << actual << '\n';
        CHECK(false);
    }
}

template<class Exception, class Action>
void throws(Action action) {
    bool caught = false;
    try {
        action();
    } catch (const Exception&) {
        caught = true;
    }
    CHECK(caught);
}

void testFactoriesAndNativePrecision() {
    const auto clamped = UColor::rgba(300, -1, 50, 300);
    CHECK(clamped.toRgba() == (ucolor::Rgba{255, 0, 50, 255}));
    CHECK(UColor::hex("#abc").toRgba() == (ucolor::Rgba{170, 187, 204, 255}));
    CHECK(UColor::hex("#AbCd").toRgba() == (ucolor::Rgba{170, 187, 204, 221}));
    CHECK(UColor::hex("11223380").toHexWithAlpha() == "#11223380");
    CHECK(UColor::rgb(255, 100, 50).toHex() == "#FF6432");

    constexpr double alpha = 0.123456789123;
    const auto p3 = UColor::displayP3(0.2, 0.4, 0.6, alpha);
    near(p3.alpha(), alpha, 0.0);
    CHECK(p3.toRgba()[3] == 31);
    const auto extended = UColor::displayP3(1.2, -0.1, 0.5).toDisplayP3();
    near(extended[0], 1.2, 2e-6);
    near(extended[1], -0.1, 2e-6);
    near(extended[2], 0.5, 2e-6);
    CHECK(UColor::css("transparent").toRgba() == (ucolor::Rgba{0, 0, 0, 0}));
    CHECK(UColor::css("rgb(255 0 127.5 / 10%)").toRgba()[3] == 26);
    CHECK(UColor::cssColorCount() == 148);
    const auto cssNames = UColor::cssColorNames();
    CHECK(cssNames.size() == 148);
    CHECK(cssNames.front() == "aliceblue" && cssNames.back() == "yellowgreen");
    CHECK(std::find(cssNames.begin(), cssNames.end(), "rebeccapurple") != cssNames.end());
    CHECK(UColor::cssColorLookup("CORAL") == std::optional<Rgb>(Rgb{255, 127, 80}));
    CHECK(!UColor::cssColorLookup("not-a-css-color"));

    throws<std::out_of_range>([] { (void)UColor::hex("#xyz"); });
    throws<std::out_of_range>([] { (void)UColor::css("unknown-color"); });
    throws<std::out_of_range>([] { (void)UColor::srgb(NAN, 0, 0); });
    throws<std::invalid_argument>([] { (void)UColor::css(std::string_view("red\0blue", 8)); });
}

void testProfileConversionsAndColorSpaces() {
    const auto color = UColor::rgb(73, 126, 201);
    const auto sRgb = ColorSpace::srgb();
    const auto nativeRgb = color.toColorSpace(sRgb);
    near(nativeRgb[0], 73.0 / 255.0, 2e-6);
    near(nativeRgb[1], 126.0 / 255.0, 2e-6);
    near(nativeRgb[2], 201.0 / 255.0, 2e-6);
    const auto roundTrip = UColor::fromColorSpace(sRgb, nativeRgb, 0.37);
    near(roundTrip.alpha(), 0.37, 0.0);
    CHECK(roundTrip.toRgb() == color.toRgb());

    const auto p3Space = ColorSpace::displayP3();
    const auto p3 = UColor::displayP3(0.25, 0.5, 0.75, 0.8);
    const auto p3Native = p3.toColorSpace(p3Space);
    near(p3Native[0], 0.25, 2e-6);
    near(p3Native[1], 0.5, 2e-6);
    near(p3Native[2], 0.75, 2e-6);
    const auto p3Again = UColor::fromICCProfile(p3Space, p3Native, 0.6);
    near(p3Again.alpha(), 0.6, 0.0);
    const auto d50 = UColor::xyzD50(0.2, 0.3, 0.4);
    const auto d50RoundTrip = UColor::fromColorSpace(ColorSpace::xyzD50(), d50.toXyzD50());
    for (std::size_t i = 0; i < 3; ++i) near(d50RoundTrip.toXyzD50()[i], d50.toXyzD50()[i], 2e-7);

    ColorSpace gray("test gray", 1,
        [](const Components& components) -> Xyz {
            if (components.size() != 1) throw std::invalid_argument("gray expects one channel");
            return {components[0], components[0], components[0]};
        },
        [](const Xyz& xyz) -> Components {
            return {(xyz[0] + xyz[1] + xyz[2]) / 3.0};
        });
    const auto grayColor = UColor::fromColorSpace(gray, {0.42}, 0.8);
    near(grayColor.toColorSpace(gray)[0], 0.42, 1e-8);
    near(grayColor.alpha(), 0.8, 0.0);
    throws<std::invalid_argument>([&] { (void)UColor::fromColorSpace(gray, {0.2, 0.3}); });
    throws<std::runtime_error>([&] {
        ColorSpace broken("broken", 3,
            [](const Components&) -> Xyz { throw std::runtime_error("profile failure"); },
            [](const Xyz&) -> Components { return {0, 0, 0}; });
        (void)UColor::fromColorSpace(broken, {0.1, 0.2, 0.3});
    });

    ColorSpace cmykProfile("fixture CMYK", 4,
        [](const Components& channels) -> Xyz {
            const auto sample = UColor::cmyk(channels[0] * 100, channels[1] * 100,
                                             channels[2] * 100, channels[3] * 100);
            return sample.toXyzD50();
        },
        [](const Xyz& xyz) -> Components {
            const auto channels = UColor::xyzD50(xyz[0], xyz[1], xyz[2]).toCmyk();
            return {channels[0] / 100, channels[1] / 100,
                    channels[2] / 100, channels[3] / 100};
        });
    const auto redFromCmyk = UColor::cmyk(0, 100, 100, 0, cmykProfile);
    CHECK(redFromCmyk.toRgb() == (Rgb{255, 0, 0}));
    const auto cmyk = redFromCmyk.toCmyk(cmykProfile);
    near(cmyk[0], 0, 0.003);
    near(cmyk[1], 100, 0.003);
    near(cmyk[2], 100, 0.003);
    near(cmyk[3], 0, 0.003);
    throws<std::runtime_error>([&] { (void)color.toCmyk(sRgb); });
}

void testAllColorSpaceFactoriesAndGetters() {
    const double alpha = 0.73;
    const std::vector<UColor> colors = {
        UColor::xyzD65(0.2, 0.3, 0.4, alpha),
        UColor::xyzD50(0.2, 0.3, 0.4, alpha),
        UColor::srgb(0.2, 0.4, 0.6, alpha),
        UColor::linearSrgb(0.2, 0.4, 0.6, alpha),
        UColor::displayP3(0.2, 0.4, 0.6, alpha),
        UColor::linearDisplayP3(0.2, 0.4, 0.6, alpha),
        UColor::a98Rgb(0.2, 0.4, 0.6, alpha),
        UColor::rec2020(0.2, 0.4, 0.6, alpha),
        UColor::proPhotoRgb(0.2, 0.4, 0.6, alpha),
        UColor::hsl(210, 50, 40, alpha),
        UColor::hwb(210, 20, 10, alpha),
        UColor::lab(50, 20, -10, alpha),
        UColor::lch(50, 20, 210, alpha),
        UColor::oklab(0.6, 0.1, -0.05, alpha),
        UColor::oklch(0.6, 0.1, 210, alpha),
        UColor::cmyk(20, 30, 40, 10, alpha)
    };
    for (const auto& color : colors) {
        near(color.alpha(), alpha, 0.0);
        const std::array<Xyz, 13> triples = {
            color.toSrgb(), color.toLinearSrgb(), color.toXyzD65(), color.toXyzD50(),
            color.toDisplayP3(), color.toLinearDisplayP3(), color.toA98Rgb(),
            color.toRec2020(), color.toProPhotoRgb(), color.toHsl(), color.toLab(),
            color.toLch(), color.toOklab()
        };
        for (const auto& triple : triples) {
            for (double component : triple) CHECK(std::isfinite(component));
        }
        const auto oklch = color.toOklch();
        const auto cmyk = color.toCmyk();
        for (double component : oklch) CHECK(std::isfinite(component));
        for (double component : cmyk) CHECK(std::isfinite(component));
        CHECK(color.toRgb().size() == 3);
        CHECK(color.toRgba().size() == 4);
        CHECK(!color.toHex().empty());
        CHECK(!color.toHexWithAlpha().empty());
    }

    const auto source = UColor::displayP3(0.25, 0.5, 0.75, alpha);
    const std::vector<ColorSpace> spaces = {
        ColorSpace::srgb(), ColorSpace::linearSrgb(), ColorSpace::displayP3(),
        ColorSpace::linearDisplayP3(), ColorSpace::a98Rgb(), ColorSpace::rec2020(),
        ColorSpace::proPhotoRgb(), ColorSpace::xyzD50()
    };
    for (const auto& space : spaces) {
        const auto native = source.toColorSpace(space);
        CHECK(native.size() == space.componentCount());
        for (double component : native) CHECK(std::isfinite(component));
        const auto converted = UColor::fromColorSpace(space, native, alpha);
        const auto roundTrip = converted.toColorSpace(space);
        for (std::size_t i = 0; i < native.size(); ++i) {
            near(roundTrip[i], native[i], 5e-5);
        }
        near(converted.alpha(), alpha, 0.0);
    }
}

void testColorUtilitiesAndEquality() {
    const auto red = UColor::rgb(255, 0, 0);
    const auto blue = UColor::rgb(0, 0, 255);
    CHECK(red.mix(blue, 0) == red);
    CHECK(red.mix(blue, 1) == blue);
    CHECK(red.mix(blue, 0.5) != red);
    throws<std::out_of_range>([&] { (void)red.mix(blue, 1.1); });
    throws<std::out_of_range>([&] { (void)red.lighten(-0.1); });

    const auto halfRed = UColor::rgba(255, 0, 0, 128);
    const auto blended = halfRed.compositeOn(UColor::rgb(255, 255, 255));
    CHECK(blended.toRgb() == (Rgb{255, 187, 187}));
    CHECK(blended.toRgba()[3] == 255);
    near(UColor::rgb(0, 0, 0).contrastRatio(UColor::rgb(255, 255, 255)), 21, 1e-12);
    CHECK(UColor::rgb(255, 255, 255).bestTextColor() == UColor::rgb(0, 0, 0));
    throws<std::logic_error>([&] { (void)halfRed.relativeLuminance(); });

    const auto gradient = UColor::gradient(red, blue, 9);
    CHECK(gradient.size() == 9);
    CHECK(gradient.front() == red);
    CHECK(gradient.back() == blue);
    CHECK(UColor::rainbow(12).size() == 12);
    throws<std::invalid_argument>([&] { (void)UColor::rainbow(0); });

    const auto equal = UColor::rgb(1, 2, 3);
    CHECK(equal == UColor::srgb(1.0 / 255, 2.0 / 255, 3.0 / 255));
    CHECK(std::hash<UColor>{}(equal) == std::hash<UColor>{}(UColor::rgb(1, 2, 3)));
    const auto positiveZero = UColor::xyzD65(0.0, 0.0, 0.0);
    const auto negativeZero = UColor::xyzD65(-0.0, 0.0, 0.0);
    CHECK(positiveZero == negativeZero);
    CHECK(std::hash<UColor>{}(positiveZero) == std::hash<UColor>{}(negativeZero));
    CHECK(equal.toString() == "UColor(r=1, g=2, b=3)");
    std::ostringstream stream;
    stream << equal;
    CHECK(stream.str() == equal.toString());
}

void testTerminalModesPalettesAndStyledOutput() {
    CHECK(UColor::detectMode(false, {{"FORCE_COLOR", "2"}}) == ColorMode::Colors256);
    CHECK(UColor::detectMode(true, {{"TERM", "xterm-256color"}}) == ColorMode::Colors256);
    CHECK(UColor::detectMode(true, {{"NO_COLOR", "1"}, {"FORCE_COLOR", "3"}}) == ColorMode::None);
    CHECK(UColor::detectMode(false, {{"FORCE_COLOR", "unexpected"}}) == ColorMode::TrueColor);

    std::vector<Rgb> ansi16(16);
    for (int i = 0; i < 16; ++i) ansi16[static_cast<std::size_t>(i)] = {i * 17, (15 - i) * 17, (i * 37) & 255};
    std::vector<Rgb> ansi256(256);
    for (int i = 0; i < 256; ++i) ansi256[static_cast<std::size_t>(i)] = {0, 1, i};
    const auto palette = ucolor::TerminalPalette::of(ansi16, ansi256);
    UColor::setTerminalPalette(palette);
    UColor::setTerminalPalette(UColor::getTerminalPalette());
    throws<std::invalid_argument>([&] {
        (void)ucolor::TerminalPalette::ansi16(std::vector<Rgb>(15));
    });
    auto invalidPalette = ansi16;
    invalidPalette[0][0] = -1;
    throws<std::out_of_range>([&] { (void)ucolor::TerminalPalette::ansi16(invalidPalette); });

    UColor::forceMode(ColorMode::Colors16);
    for (int i = 0; i < 16; ++i) {
        const auto color = UColor::rgb(ansi16[static_cast<std::size_t>(i)][0],
                                       ansi16[static_cast<std::size_t>(i)][1],
                                       ansi16[static_cast<std::size_t>(i)][2]);
        const int fg = i < 8 ? 30 + i : 90 + i - 8;
        const int bg = i < 8 ? 40 + i : 100 + i - 8;
        CHECK(color.fg() == "\033[" + std::to_string(fg) + "m");
        CHECK(color.bg() == "\033[" + std::to_string(bg) + "m");
    }
    UColor::setTerminalPalette(ucolor::TerminalPalette::ansi16(ansi16));
    CHECK(UColor::rgb(ansi16[4][0], ansi16[4][1], ansi16[4][2]).fg() == "\033[34m");
    UColor::setTerminalPalette(ucolor::TerminalPalette::colors256(ansi256));
    UColor::forceMode(ColorMode::Colors256);
    for (int i : {0, 1, 42, 196, 255}) {
        const auto color = UColor::rgb(0, 1, i);
        CHECK(color.fg() == "\033[38;5;" + std::to_string(i) + "m");
        CHECK(color.bg() == "\033[48;5;" + std::to_string(i) + "m");
    }

    UColor::forceMode(ColorMode::TrueColor);
    const auto color = UColor::rgb(12, 34, 56);
    CHECK(color.fg() == "\033[38;2;12;34;56m");
    CHECK(color.bg() == "\033[48;2;12;34;56m");
    const auto bold = color.bold();
    const auto chain = bold.italic().underline().strikethrough().italic();
    CHECK(bold.fg() == "\033[1m\033[38;2;12;34;56m");
    CHECK(chain.fg() == "\033[1m\033[3m\033[4m\033[9m\033[38;2;12;34;56m");
    CHECK(chain.wrap("x") == chain.fg() + "x\033[0m");
    CHECK(chain.toString() == "StyledColor(fg=UColor(r=12, g=34, b=56), bg=null, styles=[1, 3, 4, 9])");
    const std::array<std::pair<ucolor::StyledColor, const char*>, 7> individualStyles = {{
        {color.bold(), "1"}, {color.dim(), "2"}, {color.italic(), "3"},
        {color.underline(), "4"}, {color.blink(), "5"}, {color.reverse(), "7"},
        {color.strikethrough(), "9"}
    }};
    for (const auto& item : individualStyles) {
        CHECK(item.first.fg().find(std::string("\033[") + item.second + "m") == 0);
        CHECK(item.first.wrap("x").find("x\033[0m") != std::string::npos);
    }
    CHECK(color.wrapBg("x") == color.bg() + "x\033[0m");
    CHECK(color.bold().bg().empty());
    CHECK(color.bold().wrapBg("x") == color.bg() + "x\033[0m");
    const auto onBlue = color.bold().on(UColor::rgb(0, 0, 255)).italic();
    CHECK(onBlue.bg() == "\033[48;2;0;0;255m");
    CHECK(onBlue.wrapBg("x") == onBlue.fg() + "x\033[0m");

    const auto white = UColor::rgb(255, 255, 255);
    const auto translucent = UColor::rgba(255, 0, 0, 128);
    throws<std::logic_error>([&] { (void)translucent.bold().fg(); });
    const auto styled = translucent.bold().on(white);
    CHECK(styled.wrap("ok").find("\033[38;2;255;187;187m") != std::string::npos);
    CHECK(styled.wrap("ok").find(white.bg()) != std::string::npos);
    CHECK(UColor::strip(styled.wrap("ok")) == "ok");

    std::ostringstream output;
    color.printTo(output, "direct");
    color.bold().printlnTo(output, " style");
    CHECK(output.str() == color.wrap("direct") + color.bold().wrap(" style") + "\n");

    UColor::forceMode(ColorMode::None);
    CHECK(!UColor::isSupported());
    CHECK(translucent.bold().wrap("plain") == "plain");
    CHECK(translucent.fg().empty());
    CHECK(UColor::link("open\033[31m docs", "https://example.test") == "open␛[31m docs");
    UColor::forceMode(ColorMode::TrueColor);
    UColor::resetTerminalPalette();
    CHECK(UColor::reset() == "\033[0m");
    throws<std::invalid_argument>([] { UColor::forceMode(static_cast<ColorMode>(99)); });
}

void testTerminalTextAndNullBytes() {
    CHECK(UColor::strip("\033[31mhello\033[0m") == "hello");
    const auto color = UColor::rgb(12, 34, 56);
    const std::string rawText("A\0B", 3);
    const std::string rawWrapped = color.fg() + rawText + "\033[0m";
    CHECK(color.wrap(rawText) == rawWrapped);
    CHECK(UColor::strip(rawWrapped) == "AB");
    CHECK(UColor::strip(std::string_view("A\0B", 3)) == "AB");
    CHECK(UColor::visibleLength("\033[31mred\033[0m") == 3);
    CHECK(UColor::visibleLength("alpha\nlonger") == 6);
    CHECK(UColor::visibleLength("\xE4\xB8\xAD") == 2);
    CHECK(UColor::visibleLength("e\xCC\x81") == 1);
    CHECK(UColor::visibleLength("\xF0\x9F\x91\xA9\xE2\x80\x8D\xF0\x9F\x92\xBB") == 2);
    CHECK(UColor::escapeAnsi(std::string_view("A\0B\t\n", 5)) == "A␀B\t\n");
    CHECK(UColor::link(std::string_view("A\0B", 3), "https://example.test") ==
          "\033]8;;https://example.test\033\\A␀B\033]8;;\033\\");
    const std::string styledLink = UColor::link("open\033[31m docs", "https://example.test");
    CHECK(styledLink == "\033]8;;https://example.test\033\\open␛[31m docs\033]8;;\033\\");
    throws<std::out_of_range>([] { (void)UColor::link("text", "https://bad\nurl"); });
}

void run(const char* name, const std::function<void()>& test) {
    try {
        test();
        UColor::forceMode(ColorMode::TrueColor);
        UColor::resetTerminalPalette();
        std::cout << "PASS " << name << '\n';
    } catch (const std::exception& error) {
        UColor::forceMode(ColorMode::TrueColor);
        UColor::resetTerminalPalette();
        ++failures;
        std::cerr << "FAIL " << name << ": " << error.what() << '\n';
    }
}

} // namespace

int main() {
    run("factories and native precision", testFactoriesAndNativePrecision);
    run("profile conversions and color spaces", testProfileConversionsAndColorSpaces);
    run("all color-space factories and getters", testAllColorSpaceFactoriesAndGetters);
    run("color utilities and equality", testColorUtilitiesAndEquality);
    run("terminal modes, palettes, and styled output", testTerminalModesPalettesAndStyledOutput);
    run("terminal text and embedded NUL bytes", testTerminalTextAndNullBytes);
    if (failures != 0) {
        std::cerr << failures << " C++ test group(s) failed\n";
        return 1;
    }
    std::cout << "PASS all C++ test groups\n";
    return 0;
}
