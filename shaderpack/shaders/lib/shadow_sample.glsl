#ifndef WORLDLIGHT_SHADOW_SAMPLE
#define WORLDLIGHT_SHADOW_SAMPLE
#include "/lib/space.glsl"
#include "/lib/shadow_space.glsl"

#ifdef WL_SHADOWS
uniform sampler2D shadowtex0;
uniform sampler2D shadowtex1;
uniform sampler2D shadowcolor0;

vec3 sampleVisibility(vec3 projected) {
    float solidDepth = texture(shadowtex1, projected.xy).r;
    if (projected.z > solidDepth) return vec3(0.0);
    float layerDepth = texture(shadowtex0, projected.xy).r;
    return projected.z > layerDepth ? texture(shadowcolor0, projected.xy).rgb : vec3(1.0);
}
#endif

vec3 shadowVisibility(vec3 relative, vec3 n, float ndotl) {
#ifdef WL_SHADOWS
    float slope = 1.0 - max(0.0, ndotl);
    vec3 biased = relative + n * (0.065 + 0.085 * slope);
    vec4 shadowClip = shadowProjection * shadowModelView * vec4(biased, 1.0);
    shadowClip.xy += lightGridOffset(cameraPosition) * shadowClip.w;
    vec3 uvz = shadowClip.xyz / max(shadowClip.w, 1e-4) * 0.5 + 0.5;
    float maxPlane = max(abs(uvz.x - 0.5), abs(uvz.y - 0.5));
    float fade = max(smoothstep(0.42, 0.49, maxPlane),
                     smoothstep(float(WL_SHADOW_DISTANCE) * 0.76, float(WL_SHADOW_DISTANCE), length(relative)));
    if (fade >= 0.999 || uvz.z <= 0.0 || uvz.z >= 1.0) return vec3(1.0);
    uvz.z -= 0.00030 + 0.00044 * slope;
    vec3 sum = vec3(0.0);
    float pixel = 1.0 / float(WL_SHADOW_RESOLUTION);
    for (int y = -1; y <= 1; ++y) {
        for (int x = -1; x <= 1; ++x) {
            sum += sampleVisibility(uvz + vec3(vec2(x, y) * pixel, 0.0));
        }
    }
    return mix(sum / 9.0, vec3(1.0), fade);
#else
    return vec3(1.0);
#endif
}
#endif
