/* fminf, fmaxf and lroundf inline. The C runtime's are calls (xihdui makes them for every quad: a few percent of its
 * time); these give the same results, NaN included (xihdui uses NaN for "not known yet", so no -ffast-math). */
#ifndef HDMATH_H
#define HDMATH_H
#include <math.h>
static inline float hd_fminf(float a, float b) { return b < a || a != a ? b : a; }
static inline float hd_fmaxf(float a, float b) { return b > a || a != a ? b : a; }
static inline long hd_lroundf(float x) {         /* (halves away from zero, as lroundf) */
    long t = (long)x; float f = x - (float)t;
    return f >= 0.5f ? t + 1 : f <= -0.5f ? t - 1 : t;
}
#define fminf hd_fminf
#define fmaxf hd_fmaxf
#define lroundf hd_lroundf
#endif
