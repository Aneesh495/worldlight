#ifndef WORLDLIGHT_MATH
#define WORLDLIGHT_MATH
const float WL_PI = 3.141592653589793;
float sat(float v) { return clamp(v, 0.0, 1.0); }
float luminance(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }

vec3 linearColor(vec3 c) {
    c = max(c, vec3(0.0));
    return mix(pow((c + 0.055) / 1.055, vec3(2.4)), c / 12.92, lessThanEqual(c, vec3(0.04045)));
}

vec3 displayColor(vec3 c) {
    c = max(c, vec3(0.0));
    return mix(1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, c * 12.92, lessThanEqual(c, vec3(0.0031308)));
}

vec3 unit(vec3 v) { return v * inversesqrt(max(dot(v, v), 1e-12)); }
vec2 signNonzero(vec2 v) { return mix(vec2(-1.0), vec2(1.0), greaterThanEqual(v, vec2(0.0))); }

vec2 encodeNormal(vec3 n) {
    n /= max(abs(n.x) + abs(n.y) + abs(n.z), 1e-4);
    vec2 oct = n.z < 0.0 ? (1.0 - abs(n.yx)) * signNonzero(n.xy) : n.xy;
    return oct * 0.5 + 0.5;
}

vec3 decodeNormal(vec2 e) {
    vec2 f = e * 2.0 - 1.0;
    vec3 n = vec3(f, 1.0 - abs(f.x) - abs(f.y));
    n.xy += signNonzero(-n.xy) * max(0.0, -n.z);
    return unit(n);
}

float hash2(vec2 p) {
    vec3 k = fract(vec3(p.xyx) * 0.1031);
    k += dot(k, k.yzx + 33.33);
    return fract((k.x + k.y) * k.z);
}

float periodicNoise(vec2 p, vec2 period) {
    vec2 cell = floor(p);
    vec2 f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash2(mod(cell, period)), hash2(mod(cell + vec2(1, 0), period)), f.x),
               mix(hash2(mod(cell + vec2(0, 1), period)), hash2(mod(cell + 1.0, period)), f.x), f.y);
}

vec2 lightCoordinates(vec2 atlasCoordinate) { return clamp((atlasCoordinate * 16.0 - 0.5) / 15.0, 0.0, 1.0); }
float periodicNoise(vec2 p, float period) { return periodicNoise(p, vec2(period)); }
float pow5(float x) { float x2 = x * x; return x2 * x2 * x; }
#endif
