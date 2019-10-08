#ifndef WORLDLIGHT_HISTORY
#define WORLDLIGHT_HISTORY
#include "/lib/options.glsl"
#include "/lib/space.glsl"
#include "/lib/math.glsl"

#ifdef WL_HISTORY
uniform sampler2D colortex5;
uniform sampler2D colortex6;
uniform mat4 gbufferPreviousModelView;
uniform mat4 gbufferPreviousProjection;
uniform vec3 previousCameraPosition;
uniform int frameCounter;
uniform float frameTime;

/*
const int colortex5Format = RGBA16F;
const int colortex6Format = RGBA16F;
*/
const bool colortex5Clear = false;
const bool colortex6Clear = false;
const bool colortex5Nearest = true;
const bool colortex6Nearest = true;

vec3 reprojectBounce(vec3 current, vec3 relative, vec3 normal, int id, float signature, vec2 uv) {
    vec3 movement = cameraPosition - previousCameraPosition;
    if (frameCounter < 3 || frameTime > 0.19 || length(movement) > 2.0 ||
        abs(gbufferPreviousProjection[0][0] - gbufferProjection[0][0]) > 0.025 ||
        abs(gbufferPreviousProjection[1][1] - gbufferProjection[1][1]) > 0.025) return current;
    vec4 previousEye = gbufferPreviousModelView * vec4(relative + movement, 1.0);
    vec4 clip = gbufferPreviousProjection * previousEye;
    if (clip.w <= 0.01) return current;
    vec2 previousUv = clip.xy / clip.w * 0.5 + 0.5;
    float motion = length(previousUv - uv);
    if (!insideUV(previousUv) || motion > 0.075) return current;
    vec4 candidate = texture(colortex5, previousUv);
    vec4 surface = texture(colortex6, previousUv);
    float rebuiltDepth = -previousEye.z;
    float depthTolerance = min(0.24, 0.095 + rebuiltDepth * 0.006);
    if (candidate.a < 0.05 || abs(candidate.a - rebuiltDepth) > depthTolerance ||
        dot(normal, decodeNormal(surface.xy)) < 0.965 || int(round(surface.z * 255.0)) != id ||
        abs(surface.w - signature) > 0.035) return current;
    vec3 clipped = clamp(candidate.rgb, max(vec3(0.0), current - 0.009), current + 0.009);
    return mix(current, clipped, 0.68 * (1.0 - smoothstep(0.008, 0.075, motion)));
}
#endif
#endif
