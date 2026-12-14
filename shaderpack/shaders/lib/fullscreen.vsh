out vec2 wlScreenUv;
void main() {
    gl_Position = ftransform();
    wlScreenUv = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
}
