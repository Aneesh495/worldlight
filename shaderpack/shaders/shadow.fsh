#version 330 compatibility
#include "/lib/math.glsl"
#include "/lib/material.glsl"
uniform sampler2D gtexture;
uniform float alphaTestRef;
in vec2 wlUv;
flat in int wlMaterial;

/* RENDERTARGETS: 0 */
out vec4 transmission;

void main() {
    vec4 texel = texture(gtexture, wlUv);
    if (texel.a < max(0.10, alphaTestRef)) discard;
    vec3 filtered = vec3(0.0);
    if (wlMaterial == MAT_GLASS) filtered = mix(vec3(0.76), linearColor(texel.rgb) * 0.69, 0.81);
    if (wlMaterial == MAT_WATER) filtered = vec3(0.46, 0.72, 0.80);
    transmission = vec4(filtered, 1.0);
}
