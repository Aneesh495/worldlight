#version 330 compatibility
#define WL_SPECIAL_FORWARD
#include "/lib/water.glsl"

void main() {
    vec4 base = texture(gtexture, wlUv) * vec4(wlTint.rgb, 1.0);
    if (base.a <= 0.025) discard;
    color = wlMaterial == MAT_WATER ? shadeWater(base) : forwardMaterial(base);
}
