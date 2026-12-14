#ifndef WORLDLIGHT_ATMOSPHERE
#define WORLDLIGHT_ATMOSPHERE
#include "/lib/options.glsl"
#include "/lib/sun.glsl"

vec3 atmosphere(vec3 ray, vec3 sun, bool showDisk) {
    float airMass = 1.0 / (max(ray.y, 0.0) + 0.11);
    vec3 opticalDepth = vec3(0.065, 0.19, 0.38) * airMass;
    float theta = dot(ray, sun);
    float rayleigh = 0.60 + 0.40 * theta * theta;
    float forward = 1.0 / pow(max(0.10, 1.0 - 0.92 * theta), 1.37);
    float horizon = exp(-max(ray.y, 0.0) * 7.0);
    float day = daylight(sun);
    float twilight = exp(-abs(sun.y + 0.04) * 6.0);
    vec3 diffuse = mix(vec3(0.16, 0.36, 0.80), vec3(0.53, 0.70, 0.86), horizon * 0.52);
    diffuse *= (1.0 - exp(-opticalDepth)) * (0.38 + rayleigh);
    diffuse += vec3(0.78, 0.24, 0.057) * twilight * horizon * (0.13 + 0.40 * sat(theta));
    diffuse += solarRadiance(sun) * (0.006 * forward) * day;
    vec3 night = mix(vec3(0.009, 0.017, 0.037), vec3(0.020, 0.025, 0.049), horizon);
    vec3 result = diffuse * day + night * (1.0 - day);
    if (showDisk) {
        result += solarRadiance(sun) * 4.1 * smoothstep(0.99936, 0.99968, theta) * day * (1.0 - rainStrength);
        result += vec3(0.49, 0.57, 0.74) * (1.0 - day) * smoothstep(0.99955, 0.9998, -theta);
        vec2 sphere = vec2(atan(ray.z, ray.x), asin(clamp(ray.y, -1.0, 1.0))) * 155.0;
        vec2 cell = floor(sphere);
        float star = hash2(cell);
        float radius = length(fract(sphere) - vec2(hash2(cell + 31.0), hash2(cell + 7.0)));
        result += vec3(0.13, 0.18, 0.28) * step(0.992, star) *
                  (1.0 - smoothstep(0.02, 0.17, radius)) * (1.0 - day) * smoothstep(0.01, 0.20, ray.y);
    }
    vec3 overcast = mix(vec3(0.036, 0.048, 0.065), vec3(0.35, 0.40, 0.47), day) * (0.7 + 0.3 * max(ray.y, 0.0));
    return mix(result, overcast, rainStrength * 0.75);
}

float cloudDensity(vec2 p) {
    float field = periodicNoise(p, 128.0) * 0.62;
    field += periodicNoise(p * 2.0, 256.0) * 0.25;
    field += periodicNoise(p * 4.0, 512.0) * 0.13;
    return smoothstep(0.43 - rainStrength * 0.17, 0.72 - rainStrength * 0.13, field);
}

vec3 clouds(vec3 background, vec3 ray, vec3 sun) {
#ifdef WL_SKY_CLOUDS
    if (ray.y > 0.026 && cameraPosition.y < 194.0) {
        float t = (198.0 - cameraPosition.y) / ray.y;
        vec2 p = (mod(cameraPosition.xz, 4096.0) + ray.xz * t) / 32.0;
        p += frameTimeCounter * vec2(0.023, 0.009);
        float d = cloudDensity(p);
        float shade = cloudDensity(p + sun.xz * 0.25);
        float edge = sat(0.55 + max(0.0, d - shade) * 1.7);
        vec3 day = mix(vec3(0.29, 0.36, 0.49), vec3(0.86, 0.85, 0.79), edge);
        day = mix(day, vec3(0.27, 0.32, 0.38), rainStrength * 0.82);
        vec3 lit = mix(vec3(0.030, 0.043, 0.074), day, daylight(sun));
        float coverage = (1.0 - exp(-d * 2.1)) * smoothstep(0.026, 0.18, ray.y) *
                         (1.0 - smoothstep(187.0, 194.0, cameraPosition.y));
        return mix(background, lit, coverage);
    }
#endif
    return background;
}

vec3 aerialPerspective(vec3 color, vec3 relative, vec3 sun, float skyLight) {
    float distanceToCamera = length(relative);
    if (isEyeInWater == 1) {
        vec3 transmit = exp(-distanceToCamera * vec3(0.15, 0.063, 0.035));
        return color * transmit + vec3(0.035, 0.16, 0.20) * (1.0 - transmit);
    }
    if (isEyeInWater > 1) {
        vec3 medium = isEyeInWater == 2 ? vec3(0.70, 0.15, 0.017) : vec3(0.38, 0.50, 0.67);
        return mix(color, medium, 1.0 - exp(-distanceToCamera * 0.52));
    }
    float visibility = daylightVisibility(skyLight);
    if (visibility <= 0.0) return color;
    float nearGround = exp(-max(0.0, cameraPosition.y - 68.0) / 130.0);
    float density = (0.0023 + 0.0073 * rainStrength) * (0.60 + 0.40 * nearGround) * float(WL_FOG) / 100.0;
    float fogAmount = (1.0 - exp(-distanceToCamera * density)) * visibility;
    return mix(color, atmosphere(unit(relative), sun, false), fogAmount);
}
#endif
