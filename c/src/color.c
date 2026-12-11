#include "internal.h"
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>

bool uc_finite(double v) { return isfinite(v) != 0; }
double uc_clamp(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
static double uc_snap_unit(double v) { v=uc_clamp(v,0,1);if(v<1e-7)return 0;if(v>1-1e-7)return 1;return v; }
static double uc_signed_pow(double v, double p) { return copysign(pow(fabs(v), p), v); }
static double uc_mod(double x, double n) { double r = fmod(x, n); return r < 0 ? r + n : r; }

const char *ucolor_status_string(UColorStatus status) {
    switch (status) {
        case UCOLOR_OK: return "ok";
        case UCOLOR_ERR_ARGUMENT: return "invalid argument";
        case UCOLOR_ERR_RANGE: return "value out of range or non-finite";
        case UCOLOR_ERR_STATE: return "invalid color state";
        case UCOLOR_ERR_BUFFER: return "output buffer too small";
        case UCOLOR_ERR_PROFILE: return "color profile conversion failed";
        case UCOLOR_ERR_UNSUPPORTED: return "unsupported operation";
        default: return "unknown UColor error";
    }
}

double uc_gamma_decode(double v) {
    double m = fabs(v);
    if (m <= 0.04045) return v / 12.92;
    return copysign(pow((m + 0.055) / 1.055, 2.4), v);
}
double uc_gamma_encode(double v) {
    double m = fabs(v);
    if (m <= 0.0031308) return 12.92 * v;
    return copysign(1.055 * pow(m, 1.0 / 2.4) - 0.055, v);
}

UC3 uc_linear_srgb_xyz(double r, double g, double b) {
    return (UC3){0.4123907993*r + 0.3575843394*g + 0.1804807884*b,
                 0.2126390059*r + 0.7151686788*g + 0.0721923154*b,
                 0.0193308187*r + 0.1191947798*g + 0.9505321522*b};
}
UC3 uc_srgb_xyz(double r, double g, double b) {
    return uc_linear_srgb_xyz(uc_gamma_decode(r), uc_gamma_decode(g), uc_gamma_decode(b));
}
UC3 uc_xyz_to_linear_srgb(double x, double y, double z) {
    return (UC3){3.2409699419*x - 1.5373831776*y - 0.4986107603*z,
                -0.9692436363*x + 1.8759675015*y + 0.0415550574*z,
                 0.0556300797*x - 0.2039769589*y + 1.0569715142*z};
}
UC3 uc_xyz_to_srgb(double x, double y, double z) {
    UC3 v = uc_xyz_to_linear_srgb(x,y,z);
    return (UC3){uc_gamma_encode(v.a), uc_gamma_encode(v.b), uc_gamma_encode(v.c)};
}
UC3 uc_d50_to_d65(double x, double y, double z) {
    return (UC3){0.9555766*x - 0.0230393*y + 0.0631636*z,
                -0.0282895*x + 1.0099416*y + 0.0210077*z,
                 0.0122982*x - 0.0204830*y + 1.3299098*z};
}
UC3 uc_d65_to_d50(double x, double y, double z) {
    return (UC3){1.0478112*x + 0.0228866*y - 0.0501270*z,
                 0.0295424*x + 0.9904844*y - 0.0170491*z,
                -0.0092345*x + 0.0150436*y + 0.7521316*z};
}
UC3 uc_linear_p3_xyz(double r, double g, double b) {
    return (UC3){0.4865709486*r + 0.2656676932*g + 0.1982172852*b,
                 0.2289745641*r + 0.6917385218*g + 0.0792869141*b,
                 0.0451133819*g + 1.0439443689*b};
}
UC3 uc_p3_xyz(double r, double g, double b) { return uc_linear_p3_xyz(uc_gamma_decode(r),uc_gamma_decode(g),uc_gamma_decode(b)); }
UC3 uc_xyz_to_linear_p3(double x, double y, double z) {
    return (UC3){2.4934969119*x - 0.9313836179*y - 0.4027107845*z,
                -0.8294889696*x + 1.7626640603*y + 0.0236246858*z,
                 0.0358458302*x - 0.0761723893*y + 0.9568845240*z};
}
UC3 uc_xyz_to_p3(double x, double y, double z) { UC3 v=uc_xyz_to_linear_p3(x,y,z); return (UC3){uc_gamma_encode(v.a),uc_gamma_encode(v.b),uc_gamma_encode(v.c)}; }

UC3 uc_a98_xyz(double r, double g, double b) {
    r=uc_signed_pow(r,563.0/256.0); g=uc_signed_pow(g,563.0/256.0); b=uc_signed_pow(b,563.0/256.0);
    return (UC3){0.5767309*r+0.1855540*g+0.1881852*b,
                 0.2973769*r+0.6273491*g+0.0752741*b,
                 0.0270343*r+0.0706872*g+0.9911085*b};
}
UC3 uc_xyz_to_a98(double x,double y,double z) {
    double r=2.0413690*x-0.5649464*y-0.3446944*z;
    double g=-0.9692660*x+1.8760108*y+0.0415560*z;
    double b=0.0134474*x-0.1183897*y+1.0154096*z;
    return (UC3){uc_signed_pow(r,256.0/563.0),uc_signed_pow(g,256.0/563.0),uc_signed_pow(b,256.0/563.0)};
}
static double uc_rec_decode(double v) { double m=fabs(v), beta=0.018053968510807, alpha=1.09929682680944; return m < 4.5*beta ? v/4.5 : copysign(pow((m+alpha-1.0)/alpha,1.0/0.45),v); }
static double uc_rec_encode(double v) { double m=fabs(v), beta=0.018053968510807, alpha=1.09929682680944; return m < beta ? 4.5*v : copysign(alpha*pow(m,0.45)-(alpha-1.0),v); }
UC3 uc_rec2020_xyz(double r,double g,double b) {
    r=uc_rec_decode(r); g=uc_rec_decode(g); b=uc_rec_decode(b);
    return (UC3){0.6369580483*r+0.1446169036*g+0.1688809752*b,
                 0.2627002120*r+0.6779980715*g+0.0593017165*b,
                 0.0280726930*g+1.0609850577*b};
}
UC3 uc_xyz_to_rec2020(double x,double y,double z) {
    double r=1.7166511880*x-0.3556707838*y-0.2533662814*z;
    double g=-0.6666843518*x+1.6164812366*y+0.0157685458*z;
    double b=0.0176398574*x-0.0427706133*y+0.9421031212*z;
    return (UC3){uc_rec_encode(r),uc_rec_encode(g),uc_rec_encode(b)};
}
UC3 uc_prophoto_xyz(double r,double g,double b) {
    double mr=fabs(r), mg=fabs(g), mb=fabs(b);
    r=copysign(mr<16.0/512.0?mr/16.0:pow(mr,1.8),r);
    g=copysign(mg<16.0/512.0?mg/16.0:pow(mg,1.8),g);
    b=copysign(mb<16.0/512.0?mb/16.0:pow(mb,1.8),b);
    return uc_d50_to_d65(0.7976749*r+0.1351917*g+0.0313534*b,
                         0.2880402*r+0.7118741*g+0.0000857*b,0.8252100*b);
}
UC3 uc_xyz_to_prophoto(double x,double y,double z) {
    UC3 d=uc_d65_to_d50(x,y,z);
    double r=1.3459433*d.a-0.2556075*d.b-0.0511118*d.c;
    double g=-0.5445989*d.a+1.5081673*d.b+0.0205351*d.c;
    double b=1.2118128*d.c;
    double mr=fabs(r),mg=fabs(g),mb=fabs(b);
    return (UC3){copysign(mr<1.0/512.0?mr*16.0:pow(mr,1.0/1.8),r),
                 copysign(mg<1.0/512.0?mg*16.0:pow(mg,1.0/1.8),g),
                 copysign(mb<1.0/512.0?mb*16.0:pow(mb,1.0/1.8),b)};
}
static double uc_lab_inv(double v) { double d=6.0/29.0; return v>d?v*v*v:3*d*d*(v-4.0/29.0); }
static double uc_lab_fwd(double v) { double d=6.0/29.0; return v>d*d*d?cbrt(v):v/(3*d*d)+4.0/29.0; }
UC3 uc_lab_xyz(double l,double a,double b) {
    double fy=(l+16.0)/116.0, fx=fy+a/500.0, fz=fy-b/200.0;
    return uc_d50_to_d65(0.96422*uc_lab_inv(fx),uc_lab_inv(fy),0.82521*uc_lab_inv(fz));
}
UC3 uc_xyz_to_lab(double x,double y,double z) {
    UC3 d=uc_d65_to_d50(x,y,z);
    double fx=uc_lab_fwd(d.a/0.96422), fy=uc_lab_fwd(d.b), fz=uc_lab_fwd(d.c/0.82521);
    return (UC3){116*fy-16,500*(fx-fy),200*(fy-fz)};
}
UC3 uc_lch_xyz(double l,double c,double h) { double r=uc_mod(h,360.0)*M_PI/180.0; return uc_lab_xyz(l,c*cos(r),c*sin(r)); }
UC3 uc_xyz_to_lch(double x,double y,double z) { UC3 v=uc_xyz_to_lab(x,y,z); double c=hypot(v.b,v.c), h=c<1e-12?0.0:uc_mod(atan2(v.c,v.b)*180.0/M_PI,360.0); return (UC3){v.a,c,h}; }
UC3 uc_oklab_xyz(double l,double a,double b) {
    double lp=l+0.3963377774*a+0.2158037573*b, mp=l-0.1055613458*a-0.0638541728*b, sp=l-0.0894841775*a-1.2914855480*b;
    double ll=lp*lp*lp, mm=mp*mp*mp, ss=sp*sp*sp;
    UC3 linear={4.0767416621*ll-3.3077115913*mm+0.2309699292*ss,
                -1.2684380046*ll+2.6097574011*mm-0.3413193965*ss,
                -0.0041960863*ll-0.7034186147*mm+1.7076147010*ss};
    return uc_linear_srgb_xyz(linear.a,linear.b,linear.c);
}
UC3 uc_xyz_to_oklab(double x,double y,double z) {
    UC3 q=uc_xyz_to_linear_srgb(x,y,z);
    double ll=0.4122214708*q.a+0.5363325363*q.b+0.0514459929*q.c;
    double mm=0.2119034982*q.a+0.6806995451*q.b+0.1073969566*q.c;
    double ss=0.0883024619*q.a+0.2817188376*q.b+0.6299787005*q.c;
    double lp=cbrt(ll),mp=cbrt(mm),sp=cbrt(ss);
    return (UC3){0.2104542553*lp+0.7936177850*mp-0.0040720468*sp,
                 1.9779984951*lp-2.4285922050*mp+0.4505937099*sp,
                 0.0259040371*lp+0.7827717662*mp-0.8086757660*sp};
}
UC3 uc_oklch_xyz(double l,double c,double h) { double r=uc_mod(h,360.0)*M_PI/180.0; return uc_oklab_xyz(l,c*cos(r),c*sin(r)); }
UC3 uc_xyz_to_oklch(double x,double y,double z) { UC3 v=uc_xyz_to_oklab(x,y,z); double c=hypot(v.b,v.c),h=c<1e-12?0:uc_mod(atan2(v.c,v.b)*180/M_PI,360); return (UC3){v.a,c,h}; }

UC3 uc_hsl_srgb(double h,double s,double l) {
    s=uc_clamp(s,0,100)/100.0; l=uc_clamp(l,0,100)/100.0; h=uc_mod(h,360.0);
    double c=(1-fabs(2*l-1))*s, x=c*(1-fabs(fmod(h/60.0,2.0)-1)),m=l-c/2;
    UC3 v;
    if(h<60)v=(UC3){c,x,0}; else if(h<120)v=(UC3){x,c,0}; else if(h<180)v=(UC3){0,c,x};
    else if(h<240)v=(UC3){0,x,c}; else if(h<300)v=(UC3){x,0,c}; else v=(UC3){c,0,x};
    return (UC3){v.a+m,v.b+m,v.c+m};
}
UC3 uc_srgb_hsl(double r,double g,double b) {
    r=uc_snap_unit(r);g=uc_snap_unit(g);b=uc_snap_unit(b);
    double mx=fmax(r,fmax(g,b)),mn=fmin(r,fmin(g,b)),d=mx-mn,l=(mx+mn)/2,h=0,s=0;
    if(d!=0){s=d/(1-fabs(2*l-1)); if(mx==r)h=60*uc_mod((g-b)/d,6); else if(mx==g)h=60*((b-r)/d+2); else h=60*((r-g)/d+4);}
    return (UC3){h,s*100,l*100};
}
UC3 uc_hwb_srgb(double h,double w,double b) {
    w=uc_clamp(w,0,100)/100.0;b=uc_clamp(b,0,100)/100.0;
    double total=w+b;
    if(total>=1){double gray=total==0?0:w/total;return (UC3){gray,gray,gray};}
    UC3 pure=uc_hsl_srgb(h,100,50); double scale=1-total;
    return (UC3){pure.a*scale+w,pure.b*scale+w,pure.c*scale+w};
}
UC3 uc_cmyk_srgb(double c,double m,double y,double k) {
    c=uc_clamp(c,0,100)/100;m=uc_clamp(m,0,100)/100;y=uc_clamp(y,0,100)/100;k=uc_clamp(k,0,100)/100;
    return (UC3){(1-c)*(1-k),(1-m)*(1-k),(1-y)*(1-k)};
}
UC3 uc_srgb_cmyk(double r,double g,double b) {
    r=uc_snap_unit(r);g=uc_snap_unit(g);b=uc_snap_unit(b);double k=1-fmax(r,fmax(g,b));
    if(k>=1)return (UC3){0,0,0};
    double d=1-k;return (UC3){(1-r-k)/d*100,(1-g-k)/d*100,(1-b-k)/d*100};
}
void uc_copy3(UC3 v,double out[3]) { out[0]=v.a;out[1]=v.b;out[2]=v.c; }
UColorStatus uc_require_color(const UColor *c) { return c && uc_finite(c->x)&&uc_finite(c->y)&&uc_finite(c->z)&&uc_finite(c->alpha)&&c->alpha>=0&&c->alpha<=1?UCOLOR_OK:UCOLOR_ERR_ARGUMENT; }
UColorStatus uc_make(double x,double y,double z,double a,UColor *out) {
    if(!out)return UCOLOR_ERR_ARGUMENT;
    if(!uc_finite(x)||!uc_finite(y)||!uc_finite(z)||!uc_finite(a))return UCOLOR_ERR_RANGE;
    out->x=x;out->y=y;out->z=z;out->alpha=uc_clamp(a,0,1);return UCOLOR_OK;
}
int uc_quantize(double v) { if(!uc_finite(v))return 0;return (int)floor(uc_clamp(v,0,1)*255+0.5); }

UColorStatus ucolor_xyz_d65(double x,double y,double z,double a,UColor *out) { return uc_make(x,y,z,a,out); }
UColorStatus ucolor_xyz_d50(double x,double y,double z,double a,UColor *out) { UC3 v=uc_d50_to_d65(x,y,z);return uc_make(v.a,v.b,v.c,a,out); }
UColorStatus ucolor_rgb(int r,int g,int b,UColor *out) { return ucolor_rgba(r,g,b,255,out); }
UColorStatus ucolor_rgba(int r,int g,int b,int a,UColor *out) { UC3 v=uc_srgb_xyz(uc_clamp(r,0,255)/255.0,uc_clamp(g,0,255)/255.0,uc_clamp(b,0,255)/255.0);return uc_make(v.a,v.b,v.c,uc_clamp(a,0,255)/255.0,out); }
static UColorStatus uc_from_profile(UC3 xyz,double alpha,UColor *out){return uc_make(xyz.a,xyz.b,xyz.c,alpha,out);}
#define UC_CHECK3(a,b,c) do { if(!uc_finite(a)||!uc_finite(b)||!uc_finite(c)) return UCOLOR_ERR_RANGE; } while(0)
UColorStatus ucolor_srgb(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_srgb_xyz(r,g,b),a,out);}
UColorStatus ucolor_linear_srgb(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_linear_srgb_xyz(r,g,b),a,out);}
UColorStatus ucolor_display_p3(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_p3_xyz(r,g,b),a,out);}
UColorStatus ucolor_linear_display_p3(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_linear_p3_xyz(r,g,b),a,out);}
UColorStatus ucolor_a98_rgb(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_a98_xyz(r,g,b),a,out);}
UColorStatus ucolor_rec2020(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_rec2020_xyz(r,g,b),a,out);}
UColorStatus ucolor_prophoto_rgb(double r,double g,double b,double a,UColor*out){UC_CHECK3(r,g,b);return uc_from_profile(uc_prophoto_xyz(r,g,b),a,out);}
UColorStatus ucolor_hsl(double h,double s,double l,double a,UColor*out){UC_CHECK3(h,s,l);UC3 v=uc_hsl_srgb(h,s,l);return uc_from_profile(uc_srgb_xyz(v.a,v.b,v.c),a,out);}
UColorStatus ucolor_hwb(double h,double w,double b,double a,UColor*out){UC_CHECK3(h,w,b);UC3 v=uc_hwb_srgb(h,w,b);return uc_from_profile(uc_srgb_xyz(v.a,v.b,v.c),a,out);}
UColorStatus ucolor_lab(double l,double a,double b,double alpha,UColor*out){UC_CHECK3(l,a,b);return uc_from_profile(uc_lab_xyz(l,a,b),alpha,out);}
UColorStatus ucolor_lch(double l,double c,double h,double a,UColor*out){UC_CHECK3(l,c,h);if(c<0)return UCOLOR_ERR_RANGE;return uc_from_profile(uc_lch_xyz(l,c,h),a,out);}
UColorStatus ucolor_oklab(double l,double a,double b,double alpha,UColor*out){UC_CHECK3(l,a,b);return uc_from_profile(uc_oklab_xyz(l,a,b),alpha,out);}
UColorStatus ucolor_oklch(double l,double c,double h,double a,UColor*out){UC_CHECK3(l,c,h);if(c<0)return UCOLOR_ERR_RANGE;return uc_from_profile(uc_oklch_xyz(l,c,h),a,out);}
UColorStatus ucolor_cmyk(double c,double m,double y,double k,double a,UColor*out){UC_CHECK3(c,m,y);if(!uc_finite(k))return UCOLOR_ERR_RANGE;UC3 rgb=uc_cmyk_srgb(c,m,y,k);return uc_from_profile(uc_srgb_xyz(rgb.a,rgb.b,rgb.c),a,out);}
UColorStatus ucolor_cmyk_profile(double c,double m,double y,double k,double a,const UColorSpace*p,UColor*out){if(!p)return UCOLOR_ERR_ARGUMENT;if(p->component_count!=4)return UCOLOR_ERR_PROFILE;double v[4]={uc_clamp(c,0,100)/100,uc_clamp(m,0,100)/100,uc_clamp(y,0,100)/100,uc_clamp(k,0,100)/100};if(!uc_finite(c)||!uc_finite(m)||!uc_finite(y)||!uc_finite(k))return UCOLOR_ERR_RANGE;return ucolor_from_color_space(p,v,4,a,out);}
UColorStatus ucolor_to_cmyk_profile(const UColor*c,const UColorSpace*p,double out[4]){if(!p||!out)return UCOLOR_ERR_ARGUMENT;if(p->component_count!=4)return UCOLOR_ERR_PROFILE;double v[4];UColorStatus s=ucolor_to_color_space(c,p,v,4);if(s)return s;for(size_t i=0;i<4;i++)out[i]=v[i]*100;return UCOLOR_OK;}

UColorStatus ucolor_to_xyz_d65(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;o[0]=c->x;o[1]=c->y;o[2]=c->z;return UCOLOR_OK;}
UColorStatus ucolor_to_xyz_d50(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_d65_to_d50(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_srgb(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_srgb(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_linear_srgb(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_linear_srgb(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_display_p3(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_p3(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_linear_display_p3(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_linear_p3(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_a98_rgb(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_a98(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_rec2020(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_rec2020(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_prophoto_rgb(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_prophoto(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_hsl(const UColor*c,double o[3]){double v[3];if(ucolor_to_srgb(c,v)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_srgb_hsl(v[0],v[1],v[2]),o);return UCOLOR_OK;}
UColorStatus ucolor_to_lab(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_lab(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_lch(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_lch(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_oklab(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_oklab(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_oklch(const UColor*c,double o[3]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;uc_copy3(uc_xyz_to_oklch(c->x,c->y,c->z),o);return UCOLOR_OK;}
UColorStatus ucolor_to_cmyk(const UColor*c,double o[4]){if(uc_require_color(c)||!o)return UCOLOR_ERR_ARGUMENT;UC3 rgb=uc_xyz_to_srgb(c->x,c->y,c->z);rgb.a=uc_snap_unit(rgb.a);rgb.b=uc_snap_unit(rgb.b);rgb.c=uc_snap_unit(rgb.c);UC3 v=uc_srgb_cmyk(rgb.a,rgb.b,rgb.c);o[0]=v.a;o[1]=v.b;o[2]=v.c;o[3]=(1-fmax(rgb.a,fmax(rgb.b,rgb.c)))*100;return UCOLOR_OK;}
UColorStatus ucolor_to_rgb(const UColor*c,int o[3]){double v[3];if(!o||ucolor_to_srgb(c,v))return UCOLOR_ERR_ARGUMENT;o[0]=uc_quantize(v[0]);o[1]=uc_quantize(v[1]);o[2]=uc_quantize(v[2]);return UCOLOR_OK;}
UColorStatus ucolor_to_rgba(const UColor*c,int o[4]){if(!o||uc_require_color(c))return UCOLOR_ERR_ARGUMENT;int rgb[3];ucolor_to_rgb(c,rgb);o[0]=rgb[0];o[1]=rgb[1];o[2]=rgb[2];o[3]=(int)floor(c->alpha*255+0.5);return UCOLOR_OK;}
UColorStatus ucolor_alpha(const UColor*c,double*out){if(uc_require_color(c)||!out)return UCOLOR_ERR_ARGUMENT;*out=c->alpha;return UCOLOR_OK;}
UColorStatus ucolor_to_hex(const UColor*c,char o[8]){int rgb[3];if(!o||ucolor_to_rgb(c,rgb))return UCOLOR_ERR_ARGUMENT;snprintf(o,8,"#%02X%02X%02X",rgb[0],rgb[1],rgb[2]);return UCOLOR_OK;}
UColorStatus ucolor_to_hex_with_alpha(const UColor*c,char o[10]){int rgba[4];if(!o||ucolor_to_rgba(c,rgba))return UCOLOR_ERR_ARGUMENT;snprintf(o,10,"#%02X%02X%02X%02X",rgba[0],rgba[1],rgba[2],rgba[3]);return UCOLOR_OK;}
UColorStatus ucolor_to_string(const UColor*c,char*out,size_t cap){if(uc_require_color(c)||!out||cap==0)return UCOLOR_ERR_ARGUMENT;int rgba[4];ucolor_to_rgba(c,rgba);UColor encoded;UColorStatus s=ucolor_rgb(rgba[0],rgba[1],rgba[2],&encoded);if(s)return s;bool srgb_equivalent=c->x==encoded.x&&c->y==encoded.y&&c->z==encoded.z;int n;if(srgb_equivalent&&c->alpha==1.0)n=snprintf(out,cap,"UColor(r=%d, g=%d, b=%d)",rgba[0],rgba[1],rgba[2]);else if(srgb_equivalent)n=snprintf(out,cap,"UColor(r=%d, g=%d, b=%d, alpha=%.17g)",rgba[0],rgba[1],rgba[2],c->alpha);else n=snprintf(out,cap,"UColor(xyzD65=(%.17g, %.17g, %.17g), rgba=(%d, %d, %d), alpha=%.17g)",c->x,c->y,c->z,rgba[0],rgba[1],rgba[2],c->alpha);return n<0||(size_t)n>=cap?UCOLOR_ERR_BUFFER:UCOLOR_OK;}
bool ucolor_equal(const UColor*l,const UColor*r){return l&&r&&l->x==r->x&&l->y==r->y&&l->z==r->z&&l->alpha==r->alpha;}
uint64_t ucolor_hash(const UColor*c){if(!c)return 0;uint64_t h=1469598103934665603ULL;const double v[]={c->x,c->y,c->z,c->alpha};for(size_t i=0;i<4;i++){uint64_t b;memcpy(&b,&v[i],sizeof b);for(size_t j=0;j<8;j++){h^=(uint8_t)(b>>(j*8));h*=1099511628211ULL;}}return h;}

/* Color-space callbacks use XYZ D50 as their PCS. */
static UColorStatus cb_srgb_to(const double*c,size_t n,double o[3],void*x){(void)x;if(!c||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 v=uc_d65_to_d50(uc_srgb_xyz(c[0],c[1],c[2]).a,uc_srgb_xyz(c[0],c[1],c[2]).b,uc_srgb_xyz(c[0],c[1],c[2]).c);uc_copy3(v,o);return UCOLOR_OK;}
static UColorStatus cb_srgb_from(const double*x,double*o,size_t n,void*c){(void)c;if(!x||!o||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 d=uc_d50_to_d65(x[0],x[1],x[2]),v=uc_xyz_to_srgb(d.a,d.b,d.c);o[0]=v.a;o[1]=v.b;o[2]=v.c;return UCOLOR_OK;}
static UColorStatus cb_lin_to(const double*c,size_t n,double o[3],void*x){(void)x;if(!c||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 v=uc_d65_to_d50(uc_linear_srgb_xyz(c[0],c[1],c[2]).a,uc_linear_srgb_xyz(c[0],c[1],c[2]).b,uc_linear_srgb_xyz(c[0],c[1],c[2]).c);uc_copy3(v,o);return UCOLOR_OK;}
static UColorStatus cb_lin_from(const double*x,double*o,size_t n,void*c){(void)c;if(!x||!o||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 d=uc_d50_to_d65(x[0],x[1],x[2]),v=uc_xyz_to_linear_srgb(d.a,d.b,d.c);o[0]=v.a;o[1]=v.b;o[2]=v.c;return UCOLOR_OK;}
static UColorStatus cb_p3_to(const double*c,size_t n,double o[3],void*x){(void)x;if(!c||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 v=uc_p3_xyz(c[0],c[1],c[2]);uc_copy3(uc_d65_to_d50(v.a,v.b,v.c),o);return UCOLOR_OK;}
static UColorStatus cb_p3_from(const double*x,double*o,size_t n,void*c){(void)c;if(!x||!o||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 d=uc_d50_to_d65(x[0],x[1],x[2]),v=uc_xyz_to_p3(d.a,d.b,d.c);o[0]=v.a;o[1]=v.b;o[2]=v.c;return UCOLOR_OK;}
static UColorStatus cb_lp3_to(const double*c,size_t n,double o[3],void*x){(void)x;if(!c||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 v=uc_linear_p3_xyz(c[0],c[1],c[2]);uc_copy3(uc_d65_to_d50(v.a,v.b,v.c),o);return UCOLOR_OK;}
static UColorStatus cb_lp3_from(const double*x,double*o,size_t n,void*c){(void)c;if(!x||!o||n!=3)return UCOLOR_ERR_ARGUMENT;UC3 d=uc_d50_to_d65(x[0],x[1],x[2]),v=uc_xyz_to_linear_p3(d.a,d.b,d.c);o[0]=v.a;o[1]=v.b;o[2]=v.c;return UCOLOR_OK;}
static UColorStatus cb_xyz_to(const double*c,size_t n,double o[3],void*x){(void)x;if(!c||n!=3)return UCOLOR_ERR_ARGUMENT;memcpy(o,c,3*sizeof(double));return UCOLOR_OK;}
static UColorStatus cb_xyz_from(const double*x,double*o,size_t n,void*c){(void)c;if(!x||!o||n!=3)return UCOLOR_ERR_ARGUMENT;memcpy(o,x,3*sizeof(double));return UCOLOR_OK;}
#define UC_SPACE(n,to,from) (UColorSpace){n,3,to,from,NULL}
UColorSpace ucolor_space_srgb(void){return UC_SPACE("sRGB",cb_srgb_to,cb_srgb_from);}
UColorSpace ucolor_space_linear_srgb(void){return UC_SPACE("linear sRGB",cb_lin_to,cb_lin_from);}
UColorSpace ucolor_space_display_p3(void){return UC_SPACE("Display-P3",cb_p3_to,cb_p3_from);}
UColorSpace ucolor_space_linear_display_p3(void){return UC_SPACE("linear Display-P3",cb_lp3_to,cb_lp3_from);}
UColorSpace ucolor_space_xyz_d50(void){return UC_SPACE("XYZ D50",cb_xyz_to,cb_xyz_from);}
UColorStatus ucolor_from_color_space(const UColorSpace*s,const double*c,size_t n,double a,UColor*out){if(!s||!s->to_xyz_d50||!out||!c)return UCOLOR_ERR_ARGUMENT;if(n!=s->component_count)return UCOLOR_ERR_RANGE;for(size_t i=0;i<n;i++)if(!uc_finite(c[i]))return UCOLOR_ERR_RANGE;double xyz[3];UColorStatus st=s->to_xyz_d50(c,n,xyz,s->context);if(st!=UCOLOR_OK)return st;return uc_make(uc_d50_to_d65(xyz[0],xyz[1],xyz[2]).a,uc_d50_to_d65(xyz[0],xyz[1],xyz[2]).b,uc_d50_to_d65(xyz[0],xyz[1],xyz[2]).c,a,out);}
UColorStatus ucolor_to_color_space(const UColor*c,const UColorSpace*s,double*out,size_t n){if(uc_require_color(c)||!s||!s->from_xyz_d50||!out)return UCOLOR_ERR_ARGUMENT;if(n!=s->component_count)return UCOLOR_ERR_RANGE;UC3 xyz=uc_d65_to_d50(c->x,c->y,c->z);double d[3]={xyz.a,xyz.b,xyz.c};UColorStatus st=s->from_xyz_d50(d,out,n,s->context);if(st!=UCOLOR_OK)return st;for(size_t i=0;i<n;i++)if(!uc_finite(out[i]))return UCOLOR_ERR_RANGE;return UCOLOR_OK;}
UColorStatus ucolor_from_icc_profile(const UColorSpace*p,const double*c,size_t n,double a,UColor*out){return ucolor_from_color_space(p,c,n,a,out);}
UColorStatus ucolor_to_icc_profile(const UColor*c,const UColorSpace*p,double*out,size_t n){return ucolor_to_color_space(c,p,out,n);}

UColorStatus ucolor_composite_on(const UColor*f,const UColor*b,UColor*out){if(uc_require_color(f)||uc_require_color(b)||!out)return UCOLOR_ERR_ARGUMENT;double af=f->alpha,ab=b->alpha,ao=af+ab*(1-af);if(ao==0)return uc_make(0,0,0,0,out);double w=ab*(1-af);return uc_make((f->x*af+b->x*w)/ao,(f->y*af+b->y*w)/ao,(f->z*af+b->z*w)/ao,ao,out);}
UColorStatus ucolor_mix(const UColor*l,const UColor*r,double t,UColor*out){if(uc_require_color(l)||uc_require_color(r)||!out)return UCOLOR_ERR_ARGUMENT;if(!uc_finite(t)||t<0||t>1)return UCOLOR_ERR_RANGE;if(t==0){*out=*l;return UCOLOR_OK;}if(t==1){*out=*r;return UCOLOR_OK;}UC3 a=uc_xyz_to_oklab(l->x,l->y,l->z),b=uc_xyz_to_oklab(r->x,r->y,r->z);double aa=l->alpha*(1-t),ba=r->alpha*t,al=aa+ba;double light=al==0?0:(a.a*aa+b.a*ba)/al, ca=al==0?0:(a.b*aa+b.b*ba)/al, cb=al==0?0:(a.c*aa+b.c*ba)/al;UC3 xyz=uc_oklab_xyz(light,ca,cb);return uc_make(xyz.a,xyz.b,xyz.c,al,out);}
static UColorStatus uc_oklch_adjust(const UColor*c,double a,int kind,UColor*out){if(uc_require_color(c)||!out||!uc_finite(a))return UCOLOR_ERR_ARGUMENT;UC3 v=uc_xyz_to_oklch(c->x,c->y,c->z);if(kind!=2&&(a<0||a>1))return UCOLOR_ERR_RANGE;if(kind==0)v.a=uc_clamp(v.a+a,0,1);else if(kind==1)v.a=uc_clamp(v.a-a,0,1);else v.b=fmax(0,v.b+a);UC3 xyz=uc_oklch_xyz(v.a,v.b,v.c);return uc_make(xyz.a,xyz.b,xyz.c,c->alpha,out);}
UColorStatus ucolor_lighten(const UColor*c,double a,UColor*out){return uc_oklch_adjust(c,a,0,out);}
UColorStatus ucolor_darken(const UColor*c,double a,UColor*out){return uc_oklch_adjust(c,a,1,out);}
UColorStatus ucolor_saturate(const UColor*c,double a,UColor*out){return uc_oklch_adjust(c,a,2,out);}
UColorStatus ucolor_relative_luminance(const UColor*c,double*out){if(uc_require_color(c)||!out)return UCOLOR_ERR_ARGUMENT;if(c->alpha!=1)return UCOLOR_ERR_STATE;UC3 v=uc_xyz_to_linear_srgb(c->x,c->y,c->z);double r=uc_clamp(v.a,0,1),g=uc_clamp(v.b,0,1),b=uc_clamp(v.c,0,1);if(r<1e-7)r=0;if(r>1-1e-7)r=1;if(g<1e-7)g=0;if(g>1-1e-7)g=1;if(b<1e-7)b=0;if(b>1-1e-7)b=1;*out=0.2126*r+0.7152*g+0.0722*b;return UCOLOR_OK;}
UColorStatus ucolor_contrast_ratio(const UColor*a,const UColor*b,double*out){if(uc_require_color(a)||uc_require_color(b)||!out)return UCOLOR_ERR_ARGUMENT;double first,second;UColorStatus s=ucolor_relative_luminance(a,&first);if(s)return s;s=ucolor_relative_luminance(b,&second);if(s)return s;double lo=fmin(first,second),hi=fmax(first,second);*out=(hi+0.05)/(lo+0.05);return UCOLOR_OK;}
UColorStatus ucolor_best_text_color(const UColor*b,UColor*out){if(uc_require_color(b)||!out)return UCOLOR_ERR_ARGUMENT;if(b->alpha!=1)return UCOLOR_ERR_STATE;UColor black,white;ucolor_rgb(0,0,0,&black);ucolor_rgb(255,255,255,&white);double cb,cw;ucolor_contrast_ratio(b,&black,&cb);ucolor_contrast_ratio(b,&white,&cw);*out=cb>=cw?black:white;return UCOLOR_OK;}
UColorStatus ucolor_gradient(const UColor*f,const UColor*l,size_t n,UColor*out){if(uc_require_color(f)||uc_require_color(l)||!out)return UCOLOR_ERR_ARGUMENT;if(n==0)return UCOLOR_ERR_RANGE;if(n==1){out[0]=*f;return UCOLOR_OK;}for(size_t i=0;i<n;i++){UColorStatus s=ucolor_mix(f,l,(double)i/(double)(n-1),&out[i]);if(s)return s;}return UCOLOR_OK;}
UColorStatus ucolor_rainbow(size_t n,UColor*out){if(!out)return UCOLOR_ERR_ARGUMENT;if(n==0)return UCOLOR_ERR_RANGE;for(size_t i=0;i<n;i++){UColorStatus s=ucolor_oklch(0.72,0.16,360.0*(double)i/(double)n,1,&out[i]);if(s)return s;}return UCOLOR_OK;}

UColorStatus ucolor_hex(const char *hex,UColor*out){if(!hex||!out)return UCOLOR_ERR_ARGUMENT;if(*hex=='#')hex++;size_t n=strlen(hex);char v[9];if(n==3||n==4){for(size_t i=0;i<n;i++)v[2*i]=v[2*i+1]=hex[i];n*=2;}else if(n==6||n==8){memcpy(v,hex,n);}else return UCOLOR_ERR_RANGE;if(n==6){v[6]='F';v[7]='F';n=8;}v[8]='\0';for(size_t i=0;i<n;i++)if(!((v[i]>='0'&&v[i]<='9')||(v[i]>='A'&&v[i]<='F')||(v[i]>='a'&&v[i]<='f')))return UCOLOR_ERR_RANGE;unsigned c[4];for(size_t i=0;i<4;i++){char part[3]={v[2*i],v[2*i+1],0};c[i]=(unsigned)strtoul(part,NULL,16);}return ucolor_rgba((int)c[0],(int)c[1],(int)c[2],(int)c[3],out);}
