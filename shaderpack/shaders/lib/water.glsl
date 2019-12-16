#ifndef WORLDLIGHT_WATER
#define WORLDLIGHT_WATER
#include "/lib/forward.fsh"

uniform sampler2D depthtex1;
uniform sampler2D colortex4;

vec3 waterNormal(vec3 original, vec3 relative) {
    vec2 p = stableMaterialPoint(relative).xz;
    float a = dot(p, vec2(1.0, 0.5)) * (2.0 * WL_PI / 4.0) + 1.27 * frameTimeCounter;
    float b = dot(p, vec2(-0.25, 1.0)) * (2.0 * WL_PI / 2.0) - 0.94 * frameTimeCounter;
    float c = dot(p, vec2(0.5, -1.0)) * (2.0 * WL_PI / 8.0) + 0.48 * frameTimeCounter;
    vec2 gradient = vec2(cos(a) * 0.044 - cos(b) * 0.015 + cos(c) * 0.027,
                        cos(a) * 0.022 + cos(b) * 0.045 - cos(c) * 0.050);
    float influence = smoothstep(0.25, 0.97, abs(original.y)) * (1.0 - smoothstep(30.0, 100.0, length(relative)));
    return unit(original + vec3(gradient.x, 0.0, gradient.y) * influence);
}

vec3 reflectedScene(vec3 origin, vec3 dir, vec3 fallback) {
#if WL_REFLECTIONS > 0
    if (dir.z > 0.05 || -origin.z > 100.0) return fallback;
#if WL_REFLECTIONS == 2
    const int maxSteps = 20;
#else
    const int maxSteps = 9;
#endif
    float stepLength = max(0.31, -origin.z * 0.027);
    float travel = 0.12;
    float previousSeparation = -0.08;
    vec4 clipOrigin = gbufferProjection * vec4(origin, 1.0);
    vec4 clipDirection = gbufferProjection * vec4(dir, 0.0);
    for (int i = 0; i < maxSteps; ++i) {
        travel += stepLength;
        stepLength *= 1.17;
        if (travel > 62.0) break;
        float pointDepth = origin.z + dir.z * travel;
        if (pointDepth >= -0.06) break;
        vec4 clip = clipOrigin + clipDirection * travel;
        vec2 uv = clip.xy / max(clip.w, 1e-6) * 0.5 + 0.5;
        if (!insideUV(uv)) break;
        float depth = texture(depthtex1, uv).r;
        if (depth >= 0.999999) {
            previousSeparation = -0.08;
            continue;
        }
        float behind = viewDepth(uv, depth) - pointDepth;
        float thickness = min(0.81, 0.13 + stepLength * 0.47);
        if (i > 0 && previousSeparation < 0.0 && behind >= 0.0 && behind < thickness) {
            vec2 edge = min(uv, 1.0 - uv);
            float confidence = smoothstep(0.018, 0.16, min(edge.x, edge.y)) *
                               (1.0 - smoothstep(0.38, 1.0, travel / 62.0));
            return mix(fallback, texture(colortex4, uv).rgb, confidence * 0.82);
        }
        previousSeparation = behind;
    }
#endif
    return fallback;
}

vec4 shadeWater(vec4 base) {
    vec3 eye = wlViewPos;
    vec3 relative = toCameraRelative(eye);
    vec3 sun = sunDirection();
    vec3 original = unit(toWorldDirection(wlEyeNormal));
    if (dot(original, original) < 0.2) original = vec3(0.0, 1.0, 0.0);
    vec3 v = -unit(relative);
    original = dot(original, v) < 0.0 ? -original : original;
    vec3 n = waterNormal(original, relative);
    vec2 uv = screenUV();
    float originalDepth = texture(depthtex1, uv).r;
    vec3 back = viewPoint(uv, originalDepth);
    float thickness = clamp(length(back - eye), 0.0, 28.0);
    vec2 transmissionUV = uv;
#ifdef WL_REFRACTION
    vec3 gradient = toViewDirection(n - original);
    vec2 displaced = uv + gradient.xy * min(0.084, thickness / max(4.0, -eye.z) * 0.12);
    if (insideUV(displaced)) {
        float z = texture(depthtex1, displaced).r;
        vec3 refractedBack = viewPoint(displaced, z);
        if (refractedBack.z < eye.z - 0.055) {
            transmissionUV = displaced;
            thickness = clamp(length(refractedBack - eye), 0.0, 28.0);
        }
    }
#endif
    if (isEyeInWater == 1) thickness *= 0.28;
    vec3 transmitted = texture(colortex4, transmissionUV).rgb;
    vec3 attenuation = exp(-thickness * vec3(0.26, 0.12, 0.065));
    vec3 waterTint = mix(vec3(0.020, 0.125, 0.152), linearColor(base.rgb) * 0.31, 0.20);
    vec2 lm = lightCoordinates(wlLight);
    float access = daylightVisibility(lm.y);
    vec3 body = waterTint * (0.12 + 0.74 * access * daylight(sun)) + blockDiffuse(lm.x) * 0.04;
    vec3 through = transmitted * attenuation + body * (1.0 - attenuation);
    vec3 reflected = reflect(-v, n);
    float reflectedSky = access * smoothstep(-0.20, 0.12, reflected.y);
    vec3 fallback = body;
    if (reflectedSky > 0.0) fallback = mix(body, atmosphere(reflected, sun, false), reflectedSky);
    vec3 mirror = reflectedScene(eye, toViewDirection(reflected), fallback);
    float f = fresnel(vec3(0.0204), max(0.0, dot(n, v))).r;
    vec3 glint = directLight(vec3(0.0), n, v, sun, 0.18, 0.0, solarRadiance(sun) *
                            access * daylight(sun) * (1.0 - rainStrength));
    vec3 finalWater = mix(through, mirror, f) + glint;
    return vec4(aerialPerspective(finalWater, relative, sun, lm.y), 1.0);
}
#endif
