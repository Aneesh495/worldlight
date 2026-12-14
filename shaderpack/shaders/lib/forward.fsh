#include "/lib/atmosphere.glsl"
#include "/lib/material.glsl"
#include "/lib/brdf.glsl"

uniform sampler2D gtexture;
uniform float alphaTestRef;
in vec2 wlUv;
in vec4 wlTint;
in vec2 wlLight;
in vec3 wlEyeNormal;
in vec3 wlViewPos;
flat in int wlMaterial;

/* RENDERTARGETS: 0 */
out vec4 color;

vec4 forwardMaterial(vec4 base) {
    vec3 albedo = linearColor(base.rgb);
    vec2 lm = lightCoordinates(wlLight);
    vec3 sun = sunDirection();
    vec3 n = unit(toWorldDirection(wlEyeNormal));
    vec3 lighting = skyDiffuse(lm.y, n, sun) + blockDiffuse(lm.x) + vec3(0.035);
    vec3 radiance = albedo * lighting;
#ifdef WL_UNLIT
    radiance = albedo;
#endif
#ifdef WL_HAND
    radiance += albedo * daylightVisibility(lm.y) * daylight(sun) * 0.23;
    return vec4(radiance, base.a);
#else
    return vec4(aerialPerspective(radiance, toCameraRelative(wlViewPos), sun, lm.y), base.a);
#endif
}

#ifndef WL_SPECIAL_FORWARD
void main() {
    vec4 base = texture(gtexture, wlUv) * wlTint;
    if (base.a <= max(0.012, alphaTestRef)) discard;
    color = forwardMaterial(base);
}
#endif
