#ifndef UCOLOR_CPP_UCOLOR_HPP
#define UCOLOR_CPP_UCOLOR_HPP

#include <array>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <iosfwd>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

namespace ucolor {
namespace detail {
#include "ucolor.h"
} // namespace detail

using Rgb = std::array<int, 3>;
using Rgba = std::array<int, 4>;
using Xyz = std::array<double, 3>;
using Cmyk = std::array<double, 4>;
using Components = std::vector<double>;

enum class ColorMode {
    Auto = detail::UCOLOR_MODE_AUTO,
    TrueColor = detail::UCOLOR_MODE_TRUE_COLOR,
    Colors256 = detail::UCOLOR_MODE_256,
    Colors16 = detail::UCOLOR_MODE_16,
    None = detail::UCOLOR_MODE_NONE
};

enum class Style : unsigned {
    Bold = detail::UCOLOR_STYLE_BOLD,
    Dim = detail::UCOLOR_STYLE_DIM,
    Italic = detail::UCOLOR_STYLE_ITALIC,
    Underline = detail::UCOLOR_STYLE_UNDERLINE,
    Blink = detail::UCOLOR_STYLE_BLINK,
    Reverse = detail::UCOLOR_STYLE_REVERSE,
    Strikethrough = detail::UCOLOR_STYLE_STRIKETHROUGH
};

class UColor;
class StyledColor;
class TerminalPalette;

/** A C++ color-space adapter whose connection space is XYZ D50. */
class ColorSpace {
public:
    using ToXyzD50 = std::function<Xyz(const Components&)>;
    using FromXyzD50 = std::function<Components(const Xyz&)>;

    ColorSpace(std::string name, std::size_t componentCount,
               ToXyzD50 toXyzD50, FromXyzD50 fromXyzD50);

    const std::string& name() const noexcept { return name_; }
    std::size_t componentCount() const noexcept { return componentCount_; }

    static ColorSpace srgb();
    static ColorSpace linearSrgb();
    static ColorSpace displayP3();
    static ColorSpace linearDisplayP3();
    static ColorSpace a98Rgb();
    static ColorSpace rec2020();
    static ColorSpace proPhotoRgb();
    static ColorSpace xyzD50();

private:
    static detail::UColorStatus toXyzD50Thunk(const double* components, std::size_t count,
                                      double xyz[3], void* context) noexcept;
    static detail::UColorStatus fromXyzD50Thunk(const double xyz[3], double* components,
                                        std::size_t count, void* context) noexcept;
    detail::UColorSpace native() const noexcept;

    std::string name_;
    std::size_t componentCount_;
    ToXyzD50 toXyzD50_;
    FromXyzD50 fromXyzD50_;

    friend class UColor;
};

/** Immutable validated ANSI 16-color and xterm 256-color RGB tables. */
class TerminalPalette {
public:
    static TerminalPalette standard();
    static TerminalPalette of(const std::vector<Rgb>& colors16,
                              const std::vector<Rgb>& colors256);
    static TerminalPalette ansi16(const std::vector<Rgb>& colors16);
    static TerminalPalette colors256(const std::vector<Rgb>& colors256);

private:
    explicit TerminalPalette(const detail::UColorPalette& palette) noexcept;
    const detail::UColorPalette& native() const noexcept { return palette_; }

    detail::UColorPalette palette_{};
    friend class UColor;
};

/** Immutable D65 color with full-precision alpha, conversions, and terminal output. */
class UColor {
public:
    static UColor rgb(int red, int green, int blue);
    static UColor rgba(int red, int green, int blue, int alpha);
    static UColor hex(std::string_view value);
    static UColor css(std::string_view value);
    static UColor xyzD65(double x, double y, double z, double alpha = 1.0);
    static UColor xyzD50(double x, double y, double z, double alpha = 1.0);
    static UColor srgb(double red, double green, double blue, double alpha = 1.0);
    static UColor linearSrgb(double red, double green, double blue, double alpha = 1.0);
    static UColor displayP3(double red, double green, double blue, double alpha = 1.0);
    static UColor linearDisplayP3(double red, double green, double blue, double alpha = 1.0);
    static UColor a98Rgb(double red, double green, double blue, double alpha = 1.0);
    static UColor rec2020(double red, double green, double blue, double alpha = 1.0);
    static UColor proPhotoRgb(double red, double green, double blue, double alpha = 1.0);
    static UColor hsl(double hue, double saturation, double lightness, double alpha = 1.0);
    static UColor hwb(double hue, double whiteness, double blackness, double alpha = 1.0);
    static UColor lab(double lightness, double a, double b, double alpha = 1.0);
    static UColor lch(double lightness, double chroma, double hue, double alpha = 1.0);
    static UColor oklab(double lightness, double a, double b, double alpha = 1.0);
    static UColor oklch(double lightness, double chroma, double hue, double alpha = 1.0);
    static UColor cmyk(double cyan, double magenta, double yellow, double key,
                       double alpha = 1.0);
    static UColor cmyk(double cyan, double magenta, double yellow, double key,
                       const ColorSpace& profile, double alpha = 1.0);
    static UColor fromColorSpace(const ColorSpace& space, const Components& components,
                                 double alpha = 1.0);
    template<std::size_t N>
    static UColor fromColorSpace(const ColorSpace& space, const std::array<double, N>& components,
                                 double alpha = 1.0) {
        return fromColorSpace(space, Components(components.begin(), components.end()), alpha);
    }
    static UColor fromICCProfile(const ColorSpace& profile, const Components& components,
                                 double alpha = 1.0);
    template<std::size_t N>
    static UColor fromICCProfile(const ColorSpace& profile, const std::array<double, N>& components,
                                 double alpha = 1.0) {
        return fromICCProfile(profile, Components(components.begin(), components.end()), alpha);
    }

    static std::size_t cssColorCount() noexcept;
    static std::vector<std::string> cssColorNames();
    static std::optional<Rgb> cssColorLookup(std::string_view name);

    Rgb toRgb() const;
    Rgba toRgba() const;
    double alpha() const;
    Xyz toSrgb() const;
    Xyz toLinearSrgb() const;
    Xyz toXyzD65() const;
    Xyz toXyzD50() const;
    Xyz toDisplayP3() const;
    Xyz toLinearDisplayP3() const;
    Xyz toA98Rgb() const;
    Xyz toRec2020() const;
    Xyz toProPhotoRgb() const;
    Xyz toHsl() const;
    Xyz toLab() const;
    Xyz toLch() const;
    Xyz toOklab() const;
    Xyz toOklch() const;
    Cmyk toCmyk() const;
    Cmyk toCmyk(const ColorSpace& profile) const;
    Components toColorSpace(const ColorSpace& space) const;
    Components toICCProfile(const ColorSpace& profile) const;
    std::string toHex() const;
    std::string toHexWithAlpha() const;
    std::string toString() const;

    UColor compositeOn(const UColor& background) const;
    UColor mix(const UColor& other, double amount) const;
    UColor lighten(double amount) const;
    UColor darken(double amount) const;
    UColor saturate(double amount) const;
    double relativeLuminance() const;
    double contrastRatio(const UColor& other) const;
    UColor bestTextColor() const;
    static std::vector<UColor> gradient(const UColor& first, const UColor& last,
                                        std::size_t steps);
    static std::vector<UColor> rainbow(std::size_t steps);

    std::string fg() const;
    std::string bg() const;
    std::string wrap(std::string_view text) const;
    std::string wrapBg(std::string_view text) const;
    void printTo(std::ostream& output, std::string_view text) const;
    void printlnTo(std::ostream& output, std::string_view text) const;

    StyledColor bold() const;
    StyledColor dim() const;
    StyledColor italic() const;
    StyledColor underline() const;
    StyledColor blink() const;
    StyledColor reverse() const;
    StyledColor strikethrough() const;
    StyledColor on(const UColor& background) const;

    bool operator==(const UColor& other) const noexcept;
    bool operator!=(const UColor& other) const noexcept { return !(*this == other); }
    std::size_t hashCode() const noexcept;

    static std::string reset();
    static std::string strip(std::string_view text);
    static std::size_t visibleLength(std::string_view text);
    static std::string escapeAnsi(std::string_view text);
    static std::string link(std::string_view text, std::string_view url);

    static ColorMode detectMode(bool hasConsole,
                                const std::vector<std::pair<std::string, std::string>>& environment);
    static void forceMode(ColorMode mode);
    static ColorMode effectiveMode() noexcept;
    static bool isSupported() noexcept;
    static bool is24BitSupported() noexcept;
    static void setTerminalPalette(const TerminalPalette& palette);
    static void resetTerminalPalette() noexcept;
    static TerminalPalette getTerminalPalette();

private:
    explicit UColor(const detail::UColor& value) noexcept : value_(value) {}
    static UColor fromResult(detail::UColorStatus status, const detail::UColor& value,
                             const char* operation);
    StyledColor withStyle(Style style) const;
    static UColor fromNative(const detail::UColor& value) noexcept { return UColor(value); }
    const detail::UColor& native() const noexcept { return value_; }

    detail::UColor value_{};

    friend class StyledColor;
};

/** Immutable composition of a foreground, optional background, and SGR styles. */
class StyledColor {
public:
    StyledColor bold() const;
    StyledColor dim() const;
    StyledColor italic() const;
    StyledColor underline() const;
    StyledColor blink() const;
    StyledColor reverse() const;
    StyledColor strikethrough() const;
    StyledColor on(const UColor& background) const;

    std::string fg() const;
    std::string bg() const;
    std::string wrap(std::string_view text) const;
    std::string wrapBg(std::string_view text) const;
    void printTo(std::ostream& output, std::string_view text) const;
    void printlnTo(std::ostream& output, std::string_view text) const;
    std::string toString() const;

private:
    explicit StyledColor(const detail::UColorStyled& styled) noexcept : styled_(styled) {}
    StyledColor withStyle(Style style) const;

    detail::UColorStyled styled_{};

    friend class UColor;
};

std::ostream& operator<<(std::ostream& output, const UColor& color);
std::ostream& operator<<(std::ostream& output, const StyledColor& color);

} // namespace ucolor

namespace std {
template<> struct hash<ucolor::UColor> {
    std::size_t operator()(const ucolor::UColor& color) const noexcept {
        return color.hashCode();
    }
};
} // namespace std

#endif // UCOLOR_CPP_UCOLOR_HPP
