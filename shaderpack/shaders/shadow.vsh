#version 330 compatibility
#include "/lib/shadow_space.glsl"
uniform vec3 cameraPosition;
in vec2 mc_Entity;
out vec2 wlUv;
flat out int wlMaterial;

void main() {
    gl_Position = ftransform();
    gl_Position.xy += lightGridOffset(cameraPosition) * gl_Position.w;
    wlUv = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    wlMaterial = int(mc_Entity.x + 0.5);
}
