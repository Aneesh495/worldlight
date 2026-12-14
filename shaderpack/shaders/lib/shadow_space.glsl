#ifndef WORLDLIGHT_SHADOW_SPACE
#define WORLDLIGHT_SHADOW_SPACE
#include "/lib/options.glsl"
uniform mat4 shadowModelView;
uniform mat4 shadowProjection;

const int shadowMapResolution = WL_SHADOW_RESOLUTION;
const float shadowDistance = WL_SHADOW_DISTANCE;
const float shadowIntervalSize = 1.0;
const bool shadowtex0Nearest = true;
const bool shadowtex1Nearest = true;
const bool shadowcolor0Nearest = true;
const vec4 shadowcolor0ClearColor = vec4(1.0, 1.0, 1.0, 1.0);

vec2 lightGridOffset(vec3 camera) {
    vec4 anchor = shadowProjection * shadowModelView * vec4(-mod(camera, 256.0), 1.0);
    float halfResolution = float(WL_SHADOW_RESOLUTION) * 0.5;
    vec2 ndc = anchor.xy / max(anchor.w, 1e-4);
    return round(ndc * halfResolution) / halfResolution - ndc;
}
#endif
