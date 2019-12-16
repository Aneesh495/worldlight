#ifndef WORLDLIGHT_MATERIAL
#define WORLDLIGHT_MATERIAL
#include "/lib/options.glsl"
#include "/lib/space.glsl"
#include "/lib/math.glsl"
#include "/lib/sun.glsl"

const int MAT_ROCK = 11;
const int MAT_WOOD = 12;
const int MAT_SOIL = 13;
const int MAT_LEAF = 14;
const int MAT_SNOW = 15;
const int MAT_METAL = 16;
const int MAT_LAMP = 17;
const int MAT_LAVA = 18;
const int MAT_BRICK = 19;
const int MAT_WATER = 21;
const int MAT_GLASS = 22;

struct Surface {
    float roughness;
    float metalness;
    float porosity;
    float relief;
    float emission;
};

Surface inferredSurface(int id, vec3 color) {
    Surface surface = Surface(0.83, 0.0, 0.63, 0.15, 0.0);
    if (id == MAT_ROCK)    surface = Surface(0.79, 0.0, 0.60, 0.42, 0.0);
    if (id == MAT_WOOD)    surface = Surface(0.74, 0.0, 0.84, 0.31, 0.0);
    if (id == MAT_SOIL)    surface = Surface(0.94, 0.0, 0.90, 0.39, 0.0);
    if (id == MAT_LEAF)    surface = Surface(0.79, 0.0, 0.35, 0.10, 0.0);
    if (id == MAT_SNOW)    surface = Surface(0.89, 0.0, 0.35, 0.12, 0.0);
    if (id == MAT_METAL)   surface = Surface(0.33, 0.72, 0.06, 0.14, 0.0);
    if (id == MAT_LAMP)    surface = Surface(0.48, 0.0, 0.18, 0.12, 2.4 * smoothstep(0.20, 0.67, luminance(color)));
    if (id == MAT_LAVA)    surface = Surface(0.52, 0.0, 0.03, 0.38, 1.55 + 1.15 * luminance(color));
    if (id == MAT_BRICK)   surface = Surface(0.70, 0.0, 0.49, 0.46, 0.0);
    if (id == MAT_GLASS)   surface = Surface(0.12, 0.0, 0.00, 0.00, 0.0);
    return surface;
}

float materialRelief(vec3 point, vec3 n, int id) {
    vec2 p = abs(n.y) > 0.55 ? point.xz : (abs(n.x) > 0.55 ? point.zy : point.xy);
    if (id == MAT_WOOD) return periodicNoise(p * vec2(8.0, 2.0), vec2(32768.0, 8192.0)) * 0.75;
    vec2 brick = abs(fract(p * vec2(2.0, 4.0) + vec2(mod(floor(p.y * 4.0), 2.0) * 0.5, 0.0)) - 0.5);
    if (id == MAT_BRICK) {
        return (1.0 - smoothstep(0.40, 0.49, max(brick.x, brick.y))) * 0.75 +
               periodicNoise(p * 8.0, 32768.0) * 0.25;
    }
    return periodicNoise(p * 8.0, 32768.0) * 0.70 + periodicNoise(p * 16.0, 65536.0) * 0.30;
}

vec3 reliefNormal(vec3 n, vec3 relative, int id, float strength) {
#ifdef WL_RELIEF
    float lod = 1.0 - smoothstep(9.0, 32.0, length(relative));
    if (lod > 0.0 && strength > 0.0 && id > 0) {
        vec3 tangent = unit(cross(abs(n.y) > 0.93 ? vec3(1, 0, 0) : vec3(0, 1, 0), n));
        vec3 bitangent = cross(n, tangent);
        vec3 p = stableMaterialPoint(relative);
        float h = materialRelief(p, n, id);
        vec2 gradient = vec2(materialRelief(p + tangent * 0.029, n, id) - h,
                             materialRelief(p + bitangent * 0.029, n, id) - h);
        return unit(n - clamp(gradient.x, -0.3, 0.3) * tangent * strength * lod -
                        clamp(gradient.y, -0.3, 0.3) * bitangent * strength * lod);
    }
#endif
    return n;
}

float surfaceWater(vec3 relative, vec3 n, float sky, Surface surface) {
    float rainAccess = wetness * daylightVisibility(sky) * smoothstep(0.45, 0.96, n.y);
    if (rainAccess <= 0.0) return 0.0;
    float lowFrequency = periodicNoise(stableMaterialPoint(relative).xz, 4096.0);
    float puddle = smoothstep(0.50 + surface.porosity * 0.21, 0.78 + surface.porosity * 0.10, lowFrequency);
    return rainAccess * (0.23 + 0.77 * puddle);
}
#endif
