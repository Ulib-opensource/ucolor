#ifndef UCOLOR_H
#define UCOLOR_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#ifdef __cplusplus
extern "C" {
#endif

#define UCOLOR_ANSI16_SIZE 16u
#define UCOLOR_ANSI256_SIZE 256u
#define UCOLOR_MAX_COMPONENTS 4u
#define UCOLOR_MAX_TEXT_BYTES 4096u

typedef enum {
    UCOLOR_OK = 0,
    UCOLOR_ERR_ARGUMENT,
    UCOLOR_ERR_RANGE,
    UCOLOR_ERR_STATE,
    UCOLOR_ERR_BUFFER,
    UCOLOR_ERR_PROFILE,
    UCOLOR_ERR_UNSUPPORTED
} UColorStatus;

typedef enum {
    UCOLOR_MODE_AUTO = 0,
    UCOLOR_MODE_TRUE_COLOR,
    UCOLOR_MODE_256,
    UCOLOR_MODE_16,
    UCOLOR_MODE_NONE
} UColorMode;

typedef struct {
    double x, y, z; /* canonical XYZ D65 */
    double alpha;   /* normalized, full-precision alpha */
} UColor;

typedef struct {
    int ansi16[UCOLOR_ANSI16_SIZE][3];
    int ansi256[UCOLOR_ANSI256_SIZE][3];
} UColorPalette;

typedef UColorStatus (*UColorToXYZD50Fn)(const double *components, size_t count,
                                         double xyz[3], void *context);
typedef UColorStatus (*UColorFromXYZD50Fn)(const double xyz[3], double *components,
                                           size_t count, void *context);

typedef struct {
    const char *name;
    size_t component_count;
    UColorToXYZD50Fn to_xyz_d50;
    UColorFromXYZD50Fn from_xyz_d50;
    void *context;
} UColorSpace;

typedef struct {
    UColor foreground;
    UColor background;
    bool has_foreground;
    bool has_background;
    unsigned style_bits;
} UColorStyled;

typedef struct {
    const char *name;
    const char *value;
} UColorEnv;

typedef enum {
    UCOLOR_STYLE_BOLD = 1u << 0,
    UCOLOR_STYLE_DIM = 1u << 1,
    UCOLOR_STYLE_ITALIC = 1u << 2,
    UCOLOR_STYLE_UNDERLINE = 1u << 3,
    UCOLOR_STYLE_BLINK = 1u << 4,
    UCOLOR_STYLE_REVERSE = 1u << 5,
    UCOLOR_STYLE_STRIKETHROUGH = 1u << 6
} UColorStyle;

const char *ucolor_status_string(UColorStatus status);

/* Factories. Integer RGB(A) factories clamp byte channels; floating profiles preserve gamut. */
UColorStatus ucolor_rgb(int red, int green, int blue, UColor *out);
UColorStatus ucolor_rgba(int red, int green, int blue, int alpha, UColor *out);
UColorStatus ucolor_hex(const char *hex, UColor *out);
UColorStatus ucolor_css(const char *css, UColor *out);
size_t ucolor_css_color_count(void);
bool ucolor_css_color_lookup(const char *name, int rgb_out[3]);
UColorStatus ucolor_xyz_d65(double x, double y, double z, double alpha, UColor *out);
UColorStatus ucolor_xyz_d50(double x, double y, double z, double alpha, UColor *out);
UColorStatus ucolor_srgb(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_linear_srgb(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_display_p3(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_linear_display_p3(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_a98_rgb(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_rec2020(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_prophoto_rgb(double red, double green, double blue, double alpha, UColor *out);
UColorStatus ucolor_hsl(double hue, double saturation, double lightness, double alpha, UColor *out);
UColorStatus ucolor_hwb(double hue, double whiteness, double blackness, double alpha, UColor *out);
UColorStatus ucolor_lab(double lightness, double a, double b, double alpha, UColor *out);
UColorStatus ucolor_lch(double lightness, double chroma, double hue, double alpha, UColor *out);
UColorStatus ucolor_oklab(double lightness, double a, double b, double alpha, UColor *out);
UColorStatus ucolor_oklch(double lightness, double chroma, double hue, double alpha, UColor *out);
UColorStatus ucolor_cmyk(double cyan, double magenta, double yellow, double key, double alpha, UColor *out);
UColorStatus ucolor_cmyk_profile(double cyan, double magenta, double yellow, double key,
                                  double alpha, const UColorSpace *profile, UColor *out);
UColorStatus ucolor_to_cmyk_profile(const UColor *color, const UColorSpace *profile, double out[4]);

/* Ordered component getters. Integer channel results are clipped/rounded sRGB views. */
UColorStatus ucolor_to_rgb(const UColor *color, int out[3]);
UColorStatus ucolor_to_rgba(const UColor *color, int out[4]);
UColorStatus ucolor_to_srgb(const UColor *color, double out[3]);
UColorStatus ucolor_to_linear_srgb(const UColor *color, double out[3]);
UColorStatus ucolor_to_xyz_d65(const UColor *color, double out[3]);
UColorStatus ucolor_to_xyz_d50(const UColor *color, double out[3]);
UColorStatus ucolor_to_display_p3(const UColor *color, double out[3]);
UColorStatus ucolor_to_linear_display_p3(const UColor *color, double out[3]);
UColorStatus ucolor_to_a98_rgb(const UColor *color, double out[3]);
UColorStatus ucolor_to_rec2020(const UColor *color, double out[3]);
UColorStatus ucolor_to_prophoto_rgb(const UColor *color, double out[3]);
UColorStatus ucolor_to_hsl(const UColor *color, double out[3]);
UColorStatus ucolor_to_lab(const UColor *color, double out[3]);
UColorStatus ucolor_to_lch(const UColor *color, double out[3]);
UColorStatus ucolor_to_oklab(const UColor *color, double out[3]);
UColorStatus ucolor_to_oklch(const UColor *color, double out[3]);
UColorStatus ucolor_to_cmyk(const UColor *color, double out[4]);
UColorStatus ucolor_alpha(const UColor *color, double *out);
UColorStatus ucolor_to_hex(const UColor *color, char out[8]);
UColorStatus ucolor_to_hex_with_alpha(const UColor *color, char out[10]);
UColorStatus ucolor_to_string(const UColor *color, char *out, size_t capacity);
bool ucolor_equal(const UColor *left, const UColor *right);
uint64_t ucolor_hash(const UColor *color);

/* Color-space adapter. D50 XYZ is the adapter connection space. */
UColorSpace ucolor_space_srgb(void);
UColorSpace ucolor_space_linear_srgb(void);
UColorSpace ucolor_space_display_p3(void);
UColorSpace ucolor_space_linear_display_p3(void);
UColorSpace ucolor_space_xyz_d50(void);
UColorStatus ucolor_from_color_space(const UColorSpace *space, const double *components,
                                     size_t count, double alpha, UColor *out);
UColorStatus ucolor_to_color_space(const UColor *color, const UColorSpace *space,
                                   double *components, size_t count);
/* C has no standard ICC engine; ICC profiles are adapted via these same callbacks. */
UColorStatus ucolor_from_icc_profile(const UColorSpace *profile, const double *components,
                                     size_t count, double alpha, UColor *out);
UColorStatus ucolor_to_icc_profile(const UColor *color, const UColorSpace *profile,
                                   double *components, size_t count);

/* Color math and collections. Caller provides storage for gradient/rainbow output. */
UColorStatus ucolor_composite_on(const UColor *foreground, const UColor *background, UColor *out);
UColorStatus ucolor_mix(const UColor *left, const UColor *right, double amount, UColor *out);
UColorStatus ucolor_lighten(const UColor *color, double amount, UColor *out);
UColorStatus ucolor_darken(const UColor *color, double amount, UColor *out);
UColorStatus ucolor_saturate(const UColor *color, double amount, UColor *out);
UColorStatus ucolor_relative_luminance(const UColor *color, double *out);
UColorStatus ucolor_contrast_ratio(const UColor *left, const UColor *right, double *out);
UColorStatus ucolor_best_text_color(const UColor *background, UColor *out);
UColorStatus ucolor_gradient(const UColor *first, const UColor *last, size_t steps, UColor *out);
UColorStatus ucolor_rainbow(size_t steps, UColor *out);

/* Terminal modes, custom palettes, ANSI sequences and styled output. */
UColorMode ucolor_detect_mode(bool has_console, const UColorEnv *environment,
                              size_t environment_count);
void ucolor_force_mode(UColorMode mode);
UColorMode ucolor_effective_mode(void);
bool ucolor_is_supported(void);
bool ucolor_is_24bit_supported(void);
void ucolor_palette_standard(UColorPalette *out);
UColorStatus ucolor_palette_init(UColorPalette *out, const int (*ansi16)[3], size_t ansi16_count,
                                 const int (*ansi256)[3], size_t ansi256_count);
UColorStatus ucolor_set_terminal_palette(const UColorPalette *palette);
void ucolor_reset_terminal_palette(void);
UColorStatus ucolor_get_terminal_palette(UColorPalette *out);
UColorStatus ucolor_fg(const UColor *color, char *out, size_t capacity);
UColorStatus ucolor_bg(const UColor *color, char *out, size_t capacity);
UColorStatus ucolor_wrap(const UColor *color, const char *text, char *out, size_t capacity);
UColorStatus ucolor_wrap_bg(const UColor *color, const char *text, char *out, size_t capacity);
UColorStatus ucolor_reset(char *out, size_t capacity);
UColorStyled ucolor_styled(const UColor *foreground);
UColorStyled ucolor_styled_on(UColorStyled styled, const UColor *background);
UColorStyled ucolor_styled_add(UColorStyled styled, UColorStyle style);
UColorStatus ucolor_styled_fg(const UColorStyled *styled, char *out, size_t capacity);
UColorStatus ucolor_styled_bg(const UColorStyled *styled, char *out, size_t capacity);
UColorStatus ucolor_styled_wrap(const UColorStyled *styled, const char *text,
                                char *out, size_t capacity);
UColorStatus ucolor_styled_wrap_bg(const UColorStyled *styled, const char *text,
                                   char *out, size_t capacity);
UColorStatus ucolor_print_to(const UColor *color, FILE *stream, const char *text, bool newline);
UColorStatus ucolor_styled_print_to(const UColorStyled *styled, FILE *stream,
                                    const char *text, bool newline);

/* Terminal text. Strip/escape outputs are caller-owned buffers. */
UColorStatus ucolor_strip(const char *text, char *out, size_t capacity);
UColorStatus ucolor_strip_n(const char *text, size_t length, char *out, size_t capacity);
UColorStatus ucolor_escape_ansi(const char *text, char *out, size_t capacity);
UColorStatus ucolor_escape_ansi_n(const char *text, size_t length, char *out, size_t capacity);
UColorStatus ucolor_visible_length(const char *text, size_t *out);
UColorStatus ucolor_link(const char *text, const char *url, char *out, size_t capacity);

#ifdef __cplusplus
}
#endif
#endif
