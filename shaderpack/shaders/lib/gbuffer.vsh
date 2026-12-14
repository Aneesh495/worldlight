out vec2 wlUv;
out vec4 wlTint;
out vec2 wlLight;
out vec3 wlEyeNormal;
out vec3 wlViewPos;
flat out int wlMaterial;
#ifdef WL_VERTEX_MATERIAL
in vec2 mc_Entity;
#endif

void main() {
    vec4 eye = gl_ModelViewMatrix * gl_Vertex;
    gl_Position = gl_ProjectionMatrix * eye;
    wlViewPos = eye.xyz;
    wlUv = (gl_TextureMatrix[0] * gl_MultiTexCoord0).xy;
    wlTint = gl_Color;
    wlLight = (gl_TextureMatrix[1] * gl_MultiTexCoord1).xy;
    wlEyeNormal = gl_NormalMatrix * gl_Normal;
#ifdef WL_VERTEX_MATERIAL
    wlMaterial = clamp(int(mc_Entity.x + 0.5), 0, 254);
#else
    wlMaterial = 0;
#endif
}
