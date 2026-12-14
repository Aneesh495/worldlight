#version 330 compatibility
#include "/lib/math.glsl"
in vec4 vertexColor;
/* RENDERTARGETS: 0 */
out vec4 color;
void main() {
    color = vec4(linearColor(vertexColor.rgb), vertexColor.a);
}
