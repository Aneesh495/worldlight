#version 330 compatibility
in vec2 wlScreenUv;
uniform sampler2D colortex0;
out vec4 color;
void main() { color = vec4(texture(colortex0, wlScreenUv).rgb, 1.0); }
