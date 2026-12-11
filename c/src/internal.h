#ifndef UCOLOR_INTERNAL_H
#define UCOLOR_INTERNAL_H
#include "ucolor.h"
#include <math.h>
#include <string.h>

#define UC_EPS 1e-12
#ifndef M_PI
#define M_PI 3.14159265358979323846264338327950288
#endif

typedef struct { double a, b, c; } UC3;

bool uc_finite(double v);
double uc_clamp(double v, double lo, double hi);
double uc_gamma_decode(double v);
double uc_gamma_encode(double v);
UC3 uc_srgb_xyz(double r, double g, double b);
UC3 uc_linear_srgb_xyz(double r, double g, double b);
UC3 uc_xyz_to_srgb(double x, double y, double z);
UC3 uc_xyz_to_linear_srgb(double x, double y, double z);
UC3 uc_d50_to_d65(double x, double y, double z);
UC3 uc_d65_to_d50(double x, double y, double z);
UC3 uc_p3_xyz(double r, double g, double b);
UC3 uc_linear_p3_xyz(double r, double g, double b);
UC3 uc_xyz_to_p3(double x, double y, double z);
UC3 uc_xyz_to_linear_p3(double x, double y, double z);
UC3 uc_a98_xyz(double r, double g, double b);
UC3 uc_xyz_to_a98(double x, double y, double z);
UC3 uc_rec2020_xyz(double r, double g, double b);
UC3 uc_xyz_to_rec2020(double x, double y, double z);
UC3 uc_prophoto_xyz(double r, double g, double b);
UC3 uc_xyz_to_prophoto(double x, double y, double z);
UC3 uc_lab_xyz(double l, double a, double b);
UC3 uc_xyz_to_lab(double x, double y, double z);
UC3 uc_lch_xyz(double l, double c, double h);
UC3 uc_xyz_to_lch(double x, double y, double z);
UC3 uc_oklab_xyz(double l, double a, double b);
UC3 uc_xyz_to_oklab(double x, double y, double z);
UC3 uc_oklch_xyz(double l, double c, double h);
UC3 uc_xyz_to_oklch(double x, double y, double z);
UC3 uc_hsl_srgb(double h, double s, double l);
UC3 uc_srgb_hsl(double r, double g, double b);
UC3 uc_hwb_srgb(double h, double w, double b);
UC3 uc_cmyk_srgb(double c, double m, double y, double k);
UC3 uc_srgb_cmyk(double r, double g, double b);
void uc_copy3(UC3 value, double out[3]);
UColorStatus uc_make(double x, double y, double z, double alpha, UColor *out);
UColorStatus uc_require_color(const UColor *color);
int uc_quantize(double value);

#endif
