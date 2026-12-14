#version 330 compatibility
#include "/lib/options.glsl"
#include "/lib/targets.glsl"
#include "/lib/atmosphere.glsl"
#include "/lib/material.glsl"
#include "/lib/shadow_sample.glsl"
#include "/lib/indirect.glsl"
#include "/lib/brdf.glsl"
#include "/lib/history.glsl"

uniform sampler2D colortex0;
uniform sampler2D colortex1;
uniform sampler2D colortex2;
uniform sampler2D colortex3;
uniform sampler2D depthtex0;
in vec2 wlScreenUv;

#ifdef WL_HISTORY
/* RENDERTARGETS: 0,4,5,6 */
layout(location = 2) out vec4 bounceHistory;
layout(location = 3) out vec4 surfaceHistory;
#else
/* RENDERTARGETS: 0,4 */
#endif
layout(location = 0) out vec4 litScene;
layout(location = 1) out vec4 opaqueReference;

vec3 shadeSurface(vec3 base, int id, vec3 eye, vec3 relative, vec4 normalLight, float ao, vec3 sun) {
    vec2 lights = normalLight.zw;
    vec3 originalNormal = decodeNormal(normalLight.xy);
    Surface surface = inferredSurface(id, base);
    vec3 normal = reliefNormal(originalNormal, relative, id, surface.relief);
    vec3 viewer = -unit(relative);
    float wet = surfaceWater(relative, originalNormal, lights.y, surface);
    float roughness = mix(surface.roughness, max(0.14, surface.roughness * 0.36), wet);
    base *= 1.0 - wet * (0.12 + surface.porosity * 0.29);
    float sky = daylightVisibility(lights.y);
    vec3 lightDir = unit(toWorldDirection(shadowLightPosition));
    float ndotl = sat(dot(originalNormal, lightDir));
    float horizon = smoothstep(0.02, 0.17, abs(sun.y));
    vec3 energy = mix(vec3(0.083, 0.13, 0.24), solarRadiance(sun), daylight(sun));
    energy *= sky * horizon * (1.0 - rainStrength * 0.82);
    vec3 visibility = ndotl > 0.0 && sky > 0.015 ? shadowVisibility(relative, originalNormal, ndotl) : vec3(0.0);
    vec3 beam = directLight(base, normal, viewer, lightDir, roughness, surface.metalness, visibility * energy);
    if (id == MAT_LEAF) beam += base * energy * 0.09 * sat(dot(-normal, lightDir));
    Indirect indirect = evaluateIndirect(depthtex0, colortex1, colortex2, wlScreenUv, eye, originalNormal, lights, sun);
#if defined(WL_HISTORY) && defined(WL_BOUNCE)
    if (id >= 11 && id != MAT_LAVA && id != MAT_LAMP && -eye.z <= 45.0) {
        float signature = luminance(base) * 0.59 + rainStrength * 0.26 + daylight(sun) * 0.35 +
                          lights.x * 0.86 + lights.y * 0.73;
        indirect.bounce = reprojectBounce(indirect.bounce, relative, originalNormal, id, signature, wlScreenUv);
        bounceHistory = vec4(indirect.bounce, -eye.z);
        surfaceHistory = vec4(encodeNormal(originalNormal), float(id) / 255.0, signature);
    }
#endif
    vec3 ambient = skyDiffuse(lights.y, normal, sun) + blockDiffuse(lights.x) + vec3(0.022, 0.023, 0.028);
    float occlusion = mix(0.48, 1.0, ao) * indirect.contact;
    vec3 reflected = reflect(-viewer, normal);
    float reflectedSkyAccess = sky * smoothstep(-0.12, 0.41, reflected.y);
    vec3 spec = vec3(0.0);
    if (reflectedSkyAccess > 0.0) {
        spec = atmosphere(reflected, sun, false) * reflectedSkyAccess *
               mix(0.14, 0.72, max(wet, surface.metalness)) *
               fresnel(mix(vec3(0.038), base, surface.metalness), dot(viewer, normal));
    }
    vec3 radiance = beam + spec + base * (ambient * occlusion * (1.0 - surface.metalness * 0.56) +
                                        indirect.bounce + surface.emission);
#ifdef WL_DEBUG
    return vec3(lights, float(id) / 24.0);
#else
    return aerialPerspective(radiance, relative, sun, lights.y);
#endif
}

void main() {
#ifdef WL_HISTORY
    bounceHistory = vec4(0.0);
    surfaceHistory = vec4(0.0);
#endif
    vec4 material = texture(colortex1, wlScreenUv);
    float depth = texture(depthtex0, wlScreenUv).r;
    vec3 eye = viewPoint(wlScreenUv, depth);
    vec3 sun = sunDirection();
    vec3 relative = toCameraRelative(eye);
    vec3 color;
    if (depth >= 0.999999) {
        vec3 dir = unit(relative);
        color = clouds(atmosphere(dir, sun, true), dir, sun);
        if (isEyeInWater > 0) color = aerialPerspective(color, relative, sun, 1.0);
    } else if (material.a > 0.002) {
        vec4 normalLight = texture(colortex2, wlScreenUv);
        color = shadeSurface(material.rgb, int(round(material.a * 255.0)) - 1, eye, relative,
                             normalLight, texture(colortex3, wlScreenUv).r, sun);
    } else {
        color = texture(colortex0, wlScreenUv).rgb;
    }
    litScene = vec4(color, 1.0);
    opaqueReference = litScene;
}
