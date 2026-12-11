#include "ucolor/ucolor.hpp"

#include <algorithm>
#include <cstring>
#include <limits>
#include <ostream>
#include <sstream>

namespace ucolor {
namespace {

struct CssColorEntry { const char* name; int red; int green; int blue; };
constexpr CssColorEntry cssColors[] = {
#include "../../c/src/css_colors.inc"
};

using NativeFactory = detail::UColorStatus (*)(double, double, double, double, detail::UColor*);
using NativeGetter = detail::UColorStatus (*)(const detail::UColor*, double*);

std::string statusMessage(detail::UColorStatus status, const char* operation) {
    std::string message = operation ? operation : "UColor operation";
    message += ": ";
    const char* detail = detail::ucolor_status_string(status);
    message += detail ? detail : "unknown color error";
    return message;
}

void checkStatus(detail::UColorStatus status, const char* operation) {
    if (status == detail::UCOLOR_OK) return;
    const std::string message = statusMessage(status, operation);
    switch (status) {
        case detail::UCOLOR_ERR_ARGUMENT: throw std::invalid_argument(message);
        case detail::UCOLOR_ERR_RANGE: throw std::out_of_range(message);
        case detail::UCOLOR_ERR_STATE: throw std::logic_error(message);
        case detail::UCOLOR_ERR_BUFFER: throw std::length_error(message);
        case detail::UCOLOR_ERR_PROFILE:
        case detail::UCOLOR_ERR_UNSUPPORTED: throw std::runtime_error(message);
        default: throw std::runtime_error(message);
    }
}

std::string copyCString(std::string_view value, const char* label) {
    if (value.find('\0') != std::string_view::npos) {
        throw std::invalid_argument(std::string(label) + " must not contain an embedded NUL");
    }
    return value.empty() ? std::string{} : std::string(value.data(), value.size());
}

const char* dataOrEmpty(std::string_view value) noexcept {
    static constexpr char empty[] = "";
    return value.empty() ? empty : value.data();
}

template<std::size_t N, typename Getter>
std::array<double, N> getDoubles(const detail::UColor& color, Getter getter, const char* operation) {
    std::array<double, N> result{};
    checkStatus(getter(&color, result.data()), operation);
    return result;
}

template<std::size_t N, typename Getter>
std::array<int, N> getIntegers(const detail::UColor& color, Getter getter, const char* operation) {
    std::array<int, N> result{};
    checkStatus(getter(&color, result.data()), operation);
    return result;
}

std::string readOutput(const std::vector<char>& buffer) {
    return std::string(buffer.data());
}

ColorSpace rgbColorSpace(std::string name, NativeFactory factory, NativeGetter getter) {
    ColorSpace::ToXyzD50 toXyz = [factory](const Components& components) -> Xyz {
        if (components.size() != 3) throw std::invalid_argument("RGB color space needs three components");
        detail::UColor color{};
        checkStatus(factory(components[0], components[1], components[2], 1.0, &color),
                    "construct color-space sample");
        Xyz xyz{};
        checkStatus(detail::ucolor_to_xyz_d50(&color, xyz.data()), "convert sample to XYZ D50");
        return xyz;
    };
    ColorSpace::FromXyzD50 fromXyz = [getter](const Xyz& xyz) -> Components {
        detail::UColor color{};
        checkStatus(detail::ucolor_xyz_d50(xyz[0], xyz[1], xyz[2], 1.0, &color),
                    "construct XYZ D50 sample");
        Xyz components{};
        checkStatus(getter(&color, components.data()), "convert XYZ D50 to color space");
        return Components(components.begin(), components.end());
    };
    return ColorSpace(std::move(name), 3, std::move(toXyz), std::move(fromXyz));
}

ColorMode fromNativeMode(detail::UColorMode mode) noexcept {
    switch (mode) {
        case detail::UCOLOR_MODE_TRUE_COLOR: return ColorMode::TrueColor;
        case detail::UCOLOR_MODE_256: return ColorMode::Colors256;
        case detail::UCOLOR_MODE_16: return ColorMode::Colors16;
        case detail::UCOLOR_MODE_NONE: return ColorMode::None;
        case detail::UCOLOR_MODE_AUTO:
        default: return ColorMode::Auto;
    }
}

detail::UColorMode toNativeMode(ColorMode mode) {
    switch (mode) {
        case ColorMode::Auto: return detail::UCOLOR_MODE_AUTO;
        case ColorMode::TrueColor: return detail::UCOLOR_MODE_TRUE_COLOR;
        case ColorMode::Colors256: return detail::UCOLOR_MODE_256;
        case ColorMode::Colors16: return detail::UCOLOR_MODE_16;
        case ColorMode::None: return detail::UCOLOR_MODE_NONE;
    }
    throw std::invalid_argument("invalid UColor terminal mode");
}

constexpr const char* resetSequence = "\033[0m";

} // namespace

ColorSpace::ColorSpace(std::string name, std::size_t componentCount,
                       ToXyzD50 toXyzD50, FromXyzD50 fromXyzD50)
    : name_(std::move(name)), componentCount_(componentCount),
      toXyzD50_(std::move(toXyzD50)), fromXyzD50_(std::move(fromXyzD50)) {
    if (name_.empty()) throw std::invalid_argument("ColorSpace name must not be empty");
    if (componentCount_ == 0 || componentCount_ > UCOLOR_MAX_COMPONENTS) {
        throw std::invalid_argument("ColorSpace component count must be between 1 and 4");
    }
    if (!toXyzD50_ || !fromXyzD50_) {
        throw std::invalid_argument("ColorSpace callbacks must both be provided");
    }
}

detail::UColorStatus ColorSpace::toXyzD50Thunk(const double* components, std::size_t count,
                                       double xyz[3], void* context) noexcept {
    if (!components || !xyz || !context) return detail::UCOLOR_ERR_ARGUMENT;
    auto* space = static_cast<ColorSpace*>(context);
    if (count != space->componentCount_) return detail::UCOLOR_ERR_RANGE;
    try {
        Components values(components, components + count);
        const Xyz result = space->toXyzD50_(values);
        std::copy(result.begin(), result.end(), xyz);
        return detail::UCOLOR_OK;
    } catch (...) {
        return detail::UCOLOR_ERR_PROFILE;
    }
}

detail::UColorStatus ColorSpace::fromXyzD50Thunk(const double xyz[3], double* components,
                                         std::size_t count, void* context) noexcept {
    if (!xyz || !components || !context) return detail::UCOLOR_ERR_ARGUMENT;
    auto* space = static_cast<ColorSpace*>(context);
    if (count != space->componentCount_) return detail::UCOLOR_ERR_RANGE;
    try {
        const Xyz input{xyz[0], xyz[1], xyz[2]};
        const Components result = space->fromXyzD50_(input);
        if (result.size() != count) return detail::UCOLOR_ERR_RANGE;
        std::copy(result.begin(), result.end(), components);
        return detail::UCOLOR_OK;
    } catch (...) {
        return detail::UCOLOR_ERR_PROFILE;
    }
}

detail::UColorSpace ColorSpace::native() const noexcept {
    return {name_.c_str(), componentCount_, &ColorSpace::toXyzD50Thunk,
            &ColorSpace::fromXyzD50Thunk, const_cast<ColorSpace*>(this)};
}

ColorSpace ColorSpace::srgb() {
    return rgbColorSpace("sRGB", &detail::ucolor_srgb, &detail::ucolor_to_srgb);
}

ColorSpace ColorSpace::linearSrgb() {
    return rgbColorSpace("linear sRGB", &detail::ucolor_linear_srgb, &detail::ucolor_to_linear_srgb);
}

ColorSpace ColorSpace::displayP3() {
    return rgbColorSpace("Display-P3", &detail::ucolor_display_p3, &detail::ucolor_to_display_p3);
}

ColorSpace ColorSpace::linearDisplayP3() {
    return rgbColorSpace("linear Display-P3", &detail::ucolor_linear_display_p3,
                         &detail::ucolor_to_linear_display_p3);
}

ColorSpace ColorSpace::a98Rgb() {
    return rgbColorSpace("A98-RGB", &detail::ucolor_a98_rgb, &detail::ucolor_to_a98_rgb);
}

ColorSpace ColorSpace::rec2020() {
    return rgbColorSpace("Rec. 2020", &detail::ucolor_rec2020, &detail::ucolor_to_rec2020);
}

ColorSpace ColorSpace::proPhotoRgb() {
    return rgbColorSpace("ProPhoto RGB", &detail::ucolor_prophoto_rgb, &detail::ucolor_to_prophoto_rgb);
}

ColorSpace ColorSpace::xyzD50() {
    ToXyzD50 toXyz = [](const Components& values) -> Xyz {
        if (values.size() != 3) throw std::invalid_argument("XYZ D50 needs three components");
        return {values[0], values[1], values[2]};
    };
    FromXyzD50 fromXyz = [](const Xyz& xyz) -> Components {
        return {xyz[0], xyz[1], xyz[2]};
    };
    return ColorSpace("XYZ D50", 3, std::move(toXyz), std::move(fromXyz));
}

TerminalPalette::TerminalPalette(const detail::UColorPalette& palette) noexcept : palette_(palette) {}

TerminalPalette TerminalPalette::standard() {
    detail::UColorPalette palette{};
    detail::ucolor_palette_standard(&palette);
    return TerminalPalette(palette);
}

TerminalPalette TerminalPalette::of(const std::vector<Rgb>& colors16,
                                    const std::vector<Rgb>& colors256) {
    if (colors16.size() != UCOLOR_ANSI16_SIZE || colors256.size() != UCOLOR_ANSI256_SIZE) {
        throw std::invalid_argument("terminal palettes must contain exactly 16 and 256 colors");
    }
    int ansi16[UCOLOR_ANSI16_SIZE][3]{};
    int ansi256[UCOLOR_ANSI256_SIZE][3]{};
    for (std::size_t i = 0; i < colors16.size(); ++i) {
        std::copy(colors16[i].begin(), colors16[i].end(), ansi16[i]);
    }
    for (std::size_t i = 0; i < colors256.size(); ++i) {
        std::copy(colors256[i].begin(), colors256[i].end(), ansi256[i]);
    }
    detail::UColorPalette palette{};
    checkStatus(detail::ucolor_palette_init(&palette, ansi16, colors16.size(), ansi256, colors256.size()),
                "create terminal palette");
    return TerminalPalette(palette);
}

TerminalPalette TerminalPalette::ansi16(const std::vector<Rgb>& colors16) {
    if (colors16.size() != UCOLOR_ANSI16_SIZE) {
        throw std::invalid_argument("ANSI palette must contain exactly 16 colors");
    }
    const TerminalPalette defaults = standard();
    int ansi16[UCOLOR_ANSI16_SIZE][3]{};
    for (std::size_t i = 0; i < colors16.size(); ++i) {
        std::copy(colors16[i].begin(), colors16[i].end(), ansi16[i]);
    }
    detail::UColorPalette palette{};
    checkStatus(detail::ucolor_palette_init(&palette, ansi16, colors16.size(),
                                      defaults.palette_.ansi256, UCOLOR_ANSI256_SIZE),
                "create ANSI palette");
    return TerminalPalette(palette);
}

TerminalPalette TerminalPalette::colors256(const std::vector<Rgb>& colors256) {
    if (colors256.size() != UCOLOR_ANSI256_SIZE) {
        throw std::invalid_argument("256-color palette must contain exactly 256 colors");
    }
    const TerminalPalette defaults = standard();
    int ansi256[UCOLOR_ANSI256_SIZE][3]{};
    for (std::size_t i = 0; i < colors256.size(); ++i) {
        std::copy(colors256[i].begin(), colors256[i].end(), ansi256[i]);
    }
    detail::UColorPalette palette{};
    checkStatus(detail::ucolor_palette_init(&palette, defaults.palette_.ansi16, UCOLOR_ANSI16_SIZE,
                                      ansi256, colors256.size()),
                "create 256-color palette");
    return TerminalPalette(palette);
}

UColor UColor::fromResult(detail::UColorStatus status, const detail::UColor& value, const char* operation) {
    checkStatus(status, operation);
    return UColor(value);
}

UColor UColor::rgb(int red, int green, int blue) {
    detail::UColor value{};
    const auto status = detail::ucolor_rgb(red, green, blue, &value);
    return fromResult(status, value, "create RGB color");
}

UColor UColor::rgba(int red, int green, int blue, int alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_rgba(red, green, blue, alpha, &value);
    return fromResult(status, value, "create RGBA color");
}

UColor UColor::hex(std::string_view value) {
    const std::string input = copyCString(value, "hex color");
    detail::UColor color{};
    const auto status = detail::ucolor_hex(input.c_str(), &color);
    return fromResult(status, color, "parse hex color");
}

UColor UColor::css(std::string_view value) {
    const std::string input = copyCString(value, "CSS color");
    detail::UColor color{};
    const auto status = detail::ucolor_css(input.c_str(), &color);
    return fromResult(status, color, "parse CSS color");
}

UColor UColor::xyzD65(double x, double y, double z, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_xyz_d65(x, y, z, alpha, &value);
    return fromResult(status, value, "create XYZ D65 color");
}

UColor UColor::xyzD50(double x, double y, double z, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_xyz_d50(x, y, z, alpha, &value);
    return fromResult(status, value, "create XYZ D50 color");
}

UColor UColor::srgb(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_srgb(red, green, blue, alpha, &value);
    return fromResult(status, value, "create sRGB color");
}

UColor UColor::linearSrgb(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_linear_srgb(red, green, blue, alpha, &value);
    return fromResult(status, value, "create linear sRGB color");
}

UColor UColor::displayP3(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_display_p3(red, green, blue, alpha, &value);
    return fromResult(status, value, "create Display-P3 color");
}

UColor UColor::linearDisplayP3(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_linear_display_p3(red, green, blue, alpha, &value);
    return fromResult(status, value, "create linear Display-P3 color");
}

UColor UColor::a98Rgb(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_a98_rgb(red, green, blue, alpha, &value);
    return fromResult(status, value, "create A98-RGB color");
}

UColor UColor::rec2020(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_rec2020(red, green, blue, alpha, &value);
    return fromResult(status, value, "create Rec. 2020 color");
}

UColor UColor::proPhotoRgb(double red, double green, double blue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_prophoto_rgb(red, green, blue, alpha, &value);
    return fromResult(status, value, "create ProPhoto RGB color");
}

UColor UColor::hsl(double hue, double saturation, double lightness, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_hsl(hue, saturation, lightness, alpha, &value);
    return fromResult(status, value, "create HSL color");
}

UColor UColor::hwb(double hue, double whiteness, double blackness, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_hwb(hue, whiteness, blackness, alpha, &value);
    return fromResult(status, value, "create HWB color");
}

UColor UColor::lab(double lightness, double a, double b, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_lab(lightness, a, b, alpha, &value);
    return fromResult(status, value, "create Lab color");
}

UColor UColor::lch(double lightness, double chroma, double hue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_lch(lightness, chroma, hue, alpha, &value);
    return fromResult(status, value, "create LCH color");
}

UColor UColor::oklab(double lightness, double a, double b, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_oklab(lightness, a, b, alpha, &value);
    return fromResult(status, value, "create OKLab color");
}

UColor UColor::oklch(double lightness, double chroma, double hue, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_oklch(lightness, chroma, hue, alpha, &value);
    return fromResult(status, value, "create OKLCH color");
}

UColor UColor::cmyk(double cyan, double magenta, double yellow, double key, double alpha) {
    detail::UColor value{};
    const auto status = detail::ucolor_cmyk(cyan, magenta, yellow, key, alpha, &value);
    return fromResult(status, value, "create CMYK color");
}

UColor UColor::cmyk(double cyan, double magenta, double yellow, double key,
                    const ColorSpace& profile, double alpha) {
    const detail::UColorSpace nativeProfile = profile.native();
    detail::UColor value{};
    const auto status = detail::ucolor_cmyk_profile(cyan, magenta, yellow, key, alpha,
                                               &nativeProfile, &value);
    return fromResult(status, value, "create profile-based CMYK color");
}

UColor UColor::fromColorSpace(const ColorSpace& space, const Components& components,
                              double alpha) {
    if (components.size() != space.componentCount()) {
        throw std::invalid_argument("component count does not match " + space.name());
    }
    const detail::UColorSpace nativeSpace = space.native();
    detail::UColor value{};
    const auto status = detail::ucolor_from_color_space(&nativeSpace, components.data(),
                                                   components.size(), alpha, &value);
    return fromResult(status, value, "convert from color space");
}

UColor UColor::fromICCProfile(const ColorSpace& profile, const Components& components,
                              double alpha) {
    if (components.size() != profile.componentCount()) {
        throw std::invalid_argument("component count does not match ICC profile");
    }
    const detail::UColorSpace nativeProfile = profile.native();
    detail::UColor value{};
    const auto status = detail::ucolor_from_icc_profile(&nativeProfile, components.data(),
                                                   components.size(), alpha, &value);
    return fromResult(status, value, "convert from ICC profile adapter");
}

std::size_t UColor::cssColorCount() noexcept {
    return detail::ucolor_css_color_count();
}

std::vector<std::string> UColor::cssColorNames() {
    std::vector<std::string> names;
    names.reserve(sizeof cssColors / sizeof cssColors[0]);
    for (const auto& color : cssColors) names.emplace_back(color.name);
    return names;
}

std::optional<Rgb> UColor::cssColorLookup(std::string_view name) {
    const std::string input = copyCString(name, "CSS color name");
    Rgb rgb{};
    if (!detail::ucolor_css_color_lookup(input.c_str(), rgb.data())) return std::nullopt;
    return rgb;
}

Rgb UColor::toRgb() const {
    return getIntegers<3>(value_, &detail::ucolor_to_rgb, "convert to RGB");
}

Rgba UColor::toRgba() const {
    return getIntegers<4>(value_, &detail::ucolor_to_rgba, "convert to RGBA");
}

double UColor::alpha() const {
    double result = 0;
    checkStatus(detail::ucolor_alpha(&value_, &result), "read alpha");
    return result;
}

Xyz UColor::toSrgb() const {
    return getDoubles<3>(value_, &detail::ucolor_to_srgb, "convert to sRGB");
}

Xyz UColor::toLinearSrgb() const {
    return getDoubles<3>(value_, &detail::ucolor_to_linear_srgb, "convert to linear sRGB");
}

Xyz UColor::toXyzD65() const {
    return getDoubles<3>(value_, &detail::ucolor_to_xyz_d65, "convert to XYZ D65");
}

Xyz UColor::toXyzD50() const {
    return getDoubles<3>(value_, &detail::ucolor_to_xyz_d50, "convert to XYZ D50");
}

Xyz UColor::toDisplayP3() const {
    return getDoubles<3>(value_, &detail::ucolor_to_display_p3, "convert to Display-P3");
}

Xyz UColor::toLinearDisplayP3() const {
    return getDoubles<3>(value_, &detail::ucolor_to_linear_display_p3, "convert to linear Display-P3");
}

Xyz UColor::toA98Rgb() const {
    return getDoubles<3>(value_, &detail::ucolor_to_a98_rgb, "convert to A98-RGB");
}

Xyz UColor::toRec2020() const {
    return getDoubles<3>(value_, &detail::ucolor_to_rec2020, "convert to Rec. 2020");
}

Xyz UColor::toProPhotoRgb() const {
    return getDoubles<3>(value_, &detail::ucolor_to_prophoto_rgb, "convert to ProPhoto RGB");
}

Xyz UColor::toHsl() const {
    return getDoubles<3>(value_, &detail::ucolor_to_hsl, "convert to HSL");
}

Xyz UColor::toLab() const {
    return getDoubles<3>(value_, &detail::ucolor_to_lab, "convert to Lab");
}

Xyz UColor::toLch() const {
    return getDoubles<3>(value_, &detail::ucolor_to_lch, "convert to LCH");
}

Xyz UColor::toOklab() const {
    return getDoubles<3>(value_, &detail::ucolor_to_oklab, "convert to OKLab");
}

Xyz UColor::toOklch() const {
    return getDoubles<3>(value_, &detail::ucolor_to_oklch, "convert to OKLCH");
}

Cmyk UColor::toCmyk() const {
    return getDoubles<4>(value_, &detail::ucolor_to_cmyk, "convert to CMYK");
}

Cmyk UColor::toCmyk(const ColorSpace& profile) const {
    const detail::UColorSpace nativeProfile = profile.native();
    Cmyk result{};
    checkStatus(detail::ucolor_to_cmyk_profile(&value_, &nativeProfile, result.data()),
                "convert to profile-based CMYK");
    return result;
}

Components UColor::toColorSpace(const ColorSpace& space) const {
    const detail::UColorSpace nativeSpace = space.native();
    Components result(space.componentCount());
    checkStatus(detail::ucolor_to_color_space(&value_, &nativeSpace, result.data(), result.size()),
                "convert to color space");
    return result;
}

Components UColor::toICCProfile(const ColorSpace& profile) const {
    const detail::UColorSpace nativeProfile = profile.native();
    Components result(profile.componentCount());
    checkStatus(detail::ucolor_to_icc_profile(&value_, &nativeProfile, result.data(), result.size()),
                "convert to ICC profile adapter");
    return result;
}

std::string UColor::toHex() const {
    char result[8]{};
    checkStatus(detail::ucolor_to_hex(&value_, result), "format hex color");
    return result;
}

std::string UColor::toHexWithAlpha() const {
    char result[10]{};
    checkStatus(detail::ucolor_to_hex_with_alpha(&value_, result), "format hex color with alpha");
    return result;
}

std::string UColor::toString() const {
    char result[512]{};
    checkStatus(detail::ucolor_to_string(&value_, result, sizeof result), "format color");
    return result;
}

UColor UColor::compositeOn(const UColor& background) const {
    detail::UColor result{};
    const auto status = detail::ucolor_composite_on(&value_, &background.value_, &result);
    return fromResult(status, result, "composite colors");
}

UColor UColor::mix(const UColor& other, double amount) const {
    detail::UColor result{};
    const auto status = detail::ucolor_mix(&value_, &other.value_, amount, &result);
    return fromResult(status, result, "mix colors");
}

UColor UColor::lighten(double amount) const {
    detail::UColor result{};
    const auto status = detail::ucolor_lighten(&value_, amount, &result);
    return fromResult(status, result, "lighten color");
}

UColor UColor::darken(double amount) const {
    detail::UColor result{};
    const auto status = detail::ucolor_darken(&value_, amount, &result);
    return fromResult(status, result, "darken color");
}

UColor UColor::saturate(double amount) const {
    detail::UColor result{};
    const auto status = detail::ucolor_saturate(&value_, amount, &result);
    return fromResult(status, result, "adjust color chroma");
}

double UColor::relativeLuminance() const {
    double result = 0;
    checkStatus(detail::ucolor_relative_luminance(&value_, &result), "compute relative luminance");
    return result;
}

double UColor::contrastRatio(const UColor& other) const {
    double result = 0;
    checkStatus(detail::ucolor_contrast_ratio(&value_, &other.value_, &result), "compute contrast ratio");
    return result;
}

UColor UColor::bestTextColor() const {
    detail::UColor result{};
    const auto status = detail::ucolor_best_text_color(&value_, &result);
    return fromResult(status, result, "select best text color");
}

std::vector<UColor> UColor::gradient(const UColor& first, const UColor& last,
                                    std::size_t steps) {
    if (steps == 0) throw std::invalid_argument("gradient needs at least one color");
    std::vector<detail::UColor> nativeColors(steps);
    checkStatus(detail::ucolor_gradient(&first.value_, &last.value_, steps, nativeColors.data()),
                "create color gradient");
    std::vector<UColor> result;
    result.reserve(steps);
    for (const auto& color : nativeColors) result.push_back(UColor(color));
    return result;
}

std::vector<UColor> UColor::rainbow(std::size_t steps) {
    if (steps == 0) throw std::invalid_argument("rainbow needs at least one color");
    std::vector<detail::UColor> nativeColors(steps);
    checkStatus(detail::ucolor_rainbow(steps, nativeColors.data()), "create rainbow palette");
    std::vector<UColor> result;
    result.reserve(steps);
    for (const auto& color : nativeColors) result.push_back(UColor(color));
    return result;
}

std::string UColor::fg() const {
    char result[128]{};
    checkStatus(detail::ucolor_fg(&value_, result, sizeof result), "format foreground sequence");
    return result;
}

std::string UColor::bg() const {
    char result[128]{};
    checkStatus(detail::ucolor_bg(&value_, result, sizeof result), "format background sequence");
    return result;
}

std::string UColor::wrap(std::string_view text) const {
    if (effectiveMode() == ColorMode::None) return std::string(dataOrEmpty(text), text.size());
    const std::string prefix = fg();
    if (prefix.empty()) return std::string(dataOrEmpty(text), text.size());
    std::string result;
    result.reserve(prefix.size() + text.size() + std::char_traits<char>::length(resetSequence));
    result += prefix;
    result.append(dataOrEmpty(text), text.size());
    result += resetSequence;
    return result;
}

std::string UColor::wrapBg(std::string_view text) const {
    if (effectiveMode() == ColorMode::None) return std::string(dataOrEmpty(text), text.size());
    const std::string prefix = bg();
    if (prefix.empty()) return std::string(dataOrEmpty(text), text.size());
    std::string result;
    result.reserve(prefix.size() + text.size() + std::char_traits<char>::length(resetSequence));
    result += prefix;
    result.append(dataOrEmpty(text), text.size());
    result += resetSequence;
    return result;
}

void UColor::printTo(std::ostream& output, std::string_view text) const {
    output << wrap(text);
}

void UColor::printlnTo(std::ostream& output, std::string_view text) const {
    output << wrap(text) << '\n';
}

StyledColor UColor::withStyle(Style style) const {
    const auto styled = detail::ucolor_styled_add(detail::ucolor_styled(&value_),
                                             static_cast<detail::UColorStyle>(style));
    return StyledColor(styled);
}

StyledColor UColor::bold() const { return withStyle(Style::Bold); }
StyledColor UColor::dim() const { return withStyle(Style::Dim); }
StyledColor UColor::italic() const { return withStyle(Style::Italic); }
StyledColor UColor::underline() const { return withStyle(Style::Underline); }
StyledColor UColor::blink() const { return withStyle(Style::Blink); }
StyledColor UColor::reverse() const { return withStyle(Style::Reverse); }
StyledColor UColor::strikethrough() const { return withStyle(Style::Strikethrough); }

StyledColor UColor::on(const UColor& background) const {
    return StyledColor(detail::ucolor_styled_on(detail::ucolor_styled(&value_), &background.value_));
}

bool UColor::operator==(const UColor& other) const noexcept {
    return detail::ucolor_equal(&value_, &other.value_);
}

std::size_t UColor::hashCode() const noexcept {
    std::size_t result = 17;
    const std::hash<double> hashDouble;
    const double values[] = {value_.x, value_.y, value_.z, value_.alpha};
    for (double value : values) {
        result = result * 31 + hashDouble(value);
    }
    return result;
}

std::string UColor::reset() {
    char result[8]{};
    checkStatus(detail::ucolor_reset(result, sizeof result), "format reset sequence");
    return result;
}

std::string UColor::strip(std::string_view text) {
    if (text.size() == std::numeric_limits<std::size_t>::max()) {
        throw std::length_error("text is too large to strip");
    }
    std::vector<char> result(text.size() + 1, '\0');
    checkStatus(detail::ucolor_strip_n(dataOrEmpty(text), text.size(), result.data(), result.size()),
                "strip terminal controls");
    return readOutput(result);
}

std::size_t UColor::visibleLength(std::string_view text) {
    const std::string plain = strip(text);
    std::size_t result = 0;
    checkStatus(detail::ucolor_visible_length(plain.c_str(), &result), "measure terminal width");
    return result;
}

std::string UColor::escapeAnsi(std::string_view text) {
    if (text.size() > (std::numeric_limits<std::size_t>::max() - 1) / 4) {
        throw std::length_error("text is too large to escape");
    }
    std::vector<char> result(text.size() * 4 + 1, '\0');
    checkStatus(detail::ucolor_escape_ansi_n(dataOrEmpty(text), text.size(), result.data(), result.size()),
                "escape terminal controls");
    return readOutput(result);
}

std::string UColor::link(std::string_view text, std::string_view url) {
    const std::string linkText = escapeAnsi(text);
    const std::string linkUrl = copyCString(url, "hyperlink URL");
    const std::size_t maxSize = std::numeric_limits<std::size_t>::max();
    if (linkUrl.size() > maxSize - 64 ||
        linkText.size() > (maxSize - linkUrl.size() - 64) / 4) {
        throw std::length_error("hyperlink is too large");
    }
    const std::size_t capacity = linkText.size() * 4 + linkUrl.size() + 64;
    std::vector<char> result(capacity, '\0');
    checkStatus(detail::ucolor_link(linkText.c_str(), linkUrl.c_str(), result.data(), result.size()),
                "create OSC 8 hyperlink");
    return readOutput(result);
}

ColorMode UColor::detectMode(bool hasConsole,
                             const std::vector<std::pair<std::string, std::string>>& environment) {
    std::vector<detail::UColorEnv> nativeEnvironment;
    nativeEnvironment.reserve(environment.size());
    for (const auto& item : environment) {
        nativeEnvironment.push_back({item.first.c_str(), item.second.c_str()});
    }
    return fromNativeMode(detail::ucolor_detect_mode(hasConsole, nativeEnvironment.data(),
                                                nativeEnvironment.size()));
}

void UColor::forceMode(ColorMode mode) {
    detail::ucolor_force_mode(toNativeMode(mode));
}

ColorMode UColor::effectiveMode() noexcept {
    return fromNativeMode(detail::ucolor_effective_mode());
}

bool UColor::isSupported() noexcept {
    return detail::ucolor_is_supported();
}

bool UColor::is24BitSupported() noexcept {
    return detail::ucolor_is_24bit_supported();
}

void UColor::setTerminalPalette(const TerminalPalette& palette) {
    checkStatus(detail::ucolor_set_terminal_palette(&palette.native()), "set terminal palette");
}

void UColor::resetTerminalPalette() noexcept {
    detail::ucolor_reset_terminal_palette();
}

TerminalPalette UColor::getTerminalPalette() {
    detail::UColorPalette palette{};
    checkStatus(detail::ucolor_get_terminal_palette(&palette), "get terminal palette");
    return TerminalPalette(palette);
}

StyledColor StyledColor::withStyle(Style style) const {
    return StyledColor(detail::ucolor_styled_add(styled_, static_cast<detail::UColorStyle>(style)));
}

StyledColor StyledColor::bold() const { return withStyle(Style::Bold); }
StyledColor StyledColor::dim() const { return withStyle(Style::Dim); }
StyledColor StyledColor::italic() const { return withStyle(Style::Italic); }
StyledColor StyledColor::underline() const { return withStyle(Style::Underline); }
StyledColor StyledColor::blink() const { return withStyle(Style::Blink); }
StyledColor StyledColor::reverse() const { return withStyle(Style::Reverse); }
StyledColor StyledColor::strikethrough() const { return withStyle(Style::Strikethrough); }

StyledColor StyledColor::on(const UColor& background) const {
    return StyledColor(detail::ucolor_styled_on(styled_, &background.native()));
}

std::string StyledColor::fg() const {
    char result[512]{};
    checkStatus(detail::ucolor_styled_fg(&styled_, result, sizeof result), "format styled foreground sequence");
    return result;
}

std::string StyledColor::bg() const {
    char result[128]{};
    checkStatus(detail::ucolor_styled_bg(&styled_, result, sizeof result), "format styled background sequence");
    return result;
}

std::string StyledColor::wrap(std::string_view text) const {
    if (UColor::effectiveMode() == ColorMode::None) return std::string(dataOrEmpty(text), text.size());
    const std::string prefix = fg();
    if (prefix.empty()) return std::string(dataOrEmpty(text), text.size());
    std::string result;
    result.reserve(prefix.size() + text.size() + std::char_traits<char>::length(resetSequence));
    result += prefix;
    result.append(dataOrEmpty(text), text.size());
    result += resetSequence;
    return result;
}

std::string StyledColor::wrapBg(std::string_view text) const {
    if (UColor::effectiveMode() == ColorMode::None) return std::string(dataOrEmpty(text), text.size());
    if (!styled_.has_background && styled_.has_foreground) {
        return UColor::fromNative(styled_.foreground).wrapBg(text);
    }
    return wrap(text);
}

void StyledColor::printTo(std::ostream& output, std::string_view text) const {
    output << wrap(text);
}

void StyledColor::printlnTo(std::ostream& output, std::string_view text) const {
    output << wrap(text) << '\n';
}

std::string StyledColor::toString() const {
    const std::string foreground = styled_.has_foreground
        ? UColor::fromNative(styled_.foreground).toString() : "null";
    const std::string background = styled_.has_background
        ? UColor::fromNative(styled_.background).toString() : "null";
    const struct { unsigned bit; int code; } styles[] = {
        {detail::UCOLOR_STYLE_BOLD, 1}, {detail::UCOLOR_STYLE_DIM, 2}, {detail::UCOLOR_STYLE_ITALIC, 3},
        {detail::UCOLOR_STYLE_UNDERLINE, 4}, {detail::UCOLOR_STYLE_BLINK, 5},
        {detail::UCOLOR_STYLE_REVERSE, 7}, {detail::UCOLOR_STYLE_STRIKETHROUGH, 9}
    };
    std::ostringstream stream;
    stream << "StyledColor(fg=" << foreground << ", bg=" << background << ", styles=[";
    bool first = true;
    for (const auto& style : styles) {
        if ((styled_.style_bits & style.bit) == 0) continue;
        if (!first) stream << ", ";
        stream << style.code;
        first = false;
    }
    stream << "])";
    return stream.str();
}

std::ostream& operator<<(std::ostream& output, const UColor& color) {
    return output << color.toString();
}

std::ostream& operator<<(std::ostream& output, const StyledColor& color) {
    return output << color.toString();
}

} // namespace ucolor
