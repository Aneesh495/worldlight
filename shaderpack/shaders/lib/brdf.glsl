#ifndef WORLDLIGHT_BRDF
#define WORLDLIGHT_BRDF
#include "/lib/math.glsl"

vec3 fresnel(vec3 f0, float facing) { return f0 + (1.0 - f0) * pow5(1.0 - sat(facing)); }

vec3 directLight(vec3 base, vec3 n, vec3 v, vec3 l, float roughness, float metalness, vec3 radiance) {
    float nv = max(0.001, dot(n, v));
    float nl = max(0.0, dot(n, l));
    if (nl == 0.0) return vec3(0.0);
    vec3 h = unit(v + l);
    float nh = sat(dot(n, h));
    vec3 f = fresnel(mix(vec3(0.037), base, metalness), dot(v, h));
    float a = max(0.035, roughness * roughness);
    float a2 = a * a;
    float d0 = nh * nh * (a2 - 1.0) + 1.0;
    float distribution = a2 / max(0.00008, WL_PI * d0 * d0);
    float vis = 0.5 / max(0.001, nl * sqrt(nv * nv * (1.0 - a2) + a2) +
                                  nv * sqrt(nl * nl * (1.0 - a2) + a2));
    vec3 diffuse = base * (1.0 - metalness) * (1.0 - f) / WL_PI;
    return (diffuse + f * min(18.0, distribution * vis)) * radiance * nl;
}
#endif
