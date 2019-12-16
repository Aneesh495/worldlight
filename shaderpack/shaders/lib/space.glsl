#ifndef WORLDLIGHT_SPACE
#define WORLDLIGHT_SPACE
uniform mat4 gbufferProjection;
uniform mat4 gbufferProjectionInverse;
uniform mat4 gbufferModelView;
uniform mat4 gbufferModelViewInverse;
uniform vec3 cameraPosition;
uniform float viewWidth;
uniform float viewHeight;

vec3 viewPoint(vec2 uv, float depth) {
    vec4 eye = gbufferProjectionInverse * vec4(uv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
    return eye.xyz / max(eye.w, 1e-6);
}

vec3 toCameraRelative(vec3 eye) { return (gbufferModelViewInverse * vec4(eye, 1.0)).xyz; }
vec3 toWorldDirection(vec3 eye) { return mat3(gbufferModelViewInverse) * eye; }
vec3 toViewDirection(vec3 world) { return mat3(gbufferModelView) * world; }
vec2 screenUV() { return gl_FragCoord.xy / vec2(viewWidth, viewHeight); }

float viewDepth(vec2 uv, float depth) {
    vec4 ndc = vec4(uv * 2.0 - 1.0, depth * 2.0 - 1.0, 1.0);
    vec4 depthRow = vec4(gbufferProjectionInverse[0].z, gbufferProjectionInverse[1].z,
                         gbufferProjectionInverse[2].z, gbufferProjectionInverse[3].z);
    vec4 wRow = vec4(gbufferProjectionInverse[0].w, gbufferProjectionInverse[1].w,
                     gbufferProjectionInverse[2].w, gbufferProjectionInverse[3].w);
    return dot(depthRow, ndc) / max(dot(wRow, ndc), 1e-6);
}

bool insideUV(vec2 uv) { return all(greaterThan(uv, vec2(0.001))) && all(lessThan(uv, vec2(0.999))); }
vec3 stableMaterialPoint(vec3 relative) { return relative + mod(cameraPosition, 4096.0); }
#endif
