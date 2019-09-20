#version 330 compatibility
#include "/lib/options.glsl"
#include "/lib/math.glsl"
#include "/lib/targets.glsl"

in vec2 wlScreenUv;
uniform sampler2D colortex0;
out vec4 color;

vec3 toneMap(vec3 linear) {
    float y = luminance(linear);
#if WL_TONEMAP == 0
    return linear / (1.0 + y);
#else
    float mapped = y * (1.0 + y / 6.25) / (1.0 + y);
    return mix(linear * (mapped / max(y, 0.0001)), vec3(mapped), smoothstep(0.8, 2.4, y) * 0.34);
#endif
}

void main() {
    vec3 scene = texture(colortex0, wlScreenUv).rgb;
    scene *= float(WL_EXPOSURE) / 100.0;
    vec3 outputColor = displayColor(toneMap(max(vec3(0.0), scene)));
    float dither = (hash2(gl_FragCoord.xy) - 0.5) / 255.0;
    color = vec4(clamp(outputColor + dither, 0.0, 1.0), 1.0);
}
