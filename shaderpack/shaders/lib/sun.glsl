#ifndef WORLDLIGHT_SUN
#define WORLDLIGHT_SUN
#include "/lib/math.glsl"
#include "/lib/space.glsl"

uniform vec3 sunPosition;
uniform vec3 shadowLightPosition;
uniform vec3 fogColor;
uniform float rainStrength;
uniform float wetness;
uniform int isEyeInWater;
uniform float frameTimeCounter;

vec3 sunDirection() { return unit(toWorldDirection(sunPosition)); }
float daylight(vec3 sun) { return smoothstep(-0.24, 0.16, sun.y); }
float daylightVisibility(float sky) { return smoothstep(0.20, 0.94, sky); }

vec3 solarRadiance(vec3 sun) {
    float elevation = max(0.0, sun.y);
    float mass = 1.0 / (elevation + 0.20);
    return vec3(2.75, 2.52, 2.26) * exp(-mass * vec3(0.09, 0.22, 0.47));
}

vec3 skyDiffuse(float sky, vec3 n, vec3 sun) {
    vec3 night = vec3(0.026, 0.044, 0.086);
    vec3 day = mix(vec3(0.23, 0.32, 0.45), vec3(0.33, 0.52, 0.78), sat(n.y * 0.5 + 0.5));
    day = mix(day, vec3(0.29, 0.33, 0.38), rainStrength * 0.72);
    return mix(night, day, daylight(sun)) * daylightVisibility(sky);
}

vec3 blockDiffuse(float block) {
    float energy = block * block * (0.19 + 0.90 * block);
    return vec3(1.0, 0.53, 0.22) * energy;
}
#endif
