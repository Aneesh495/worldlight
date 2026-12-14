#include "/lib/math.glsl"
#include "/lib/space.glsl"

uniform sampler2D gtexture;
uniform float alphaTestRef;
#ifdef WL_ENTITY
uniform vec4 entityColor;
#endif
in vec2 wlUv;
in vec4 wlTint;
in vec2 wlLight;
in vec3 wlEyeNormal;
in vec3 wlViewPos;
flat in int wlMaterial;

/* RENDERTARGETS: 0,1,2,3 */
layout(location = 0) out vec4 scene;
layout(location = 1) out vec4 material;
layout(location = 2) out vec4 normalLight;
layout(location = 3) out vec4 properties;

void main() {
    vec4 texel = texture(gtexture, wlUv);
#ifdef WL_VERTEX_MATERIAL
    float alpha = texel.a;
    float ao = wlTint.a;
#else
    float alpha = texel.a * wlTint.a;
    float ao = 1.0;
#endif
    if (alpha < max(0.10, alphaTestRef)) discard;
    vec3 color = texel.rgb * wlTint.rgb;
#ifdef WL_ENTITY
    color = mix(color, entityColor.rgb, entityColor.a);
#endif
    vec3 linear = linearColor(color);
    vec2 lights = lightCoordinates(wlLight);
    vec3 normal = unit(toWorldDirection(wlEyeNormal));
    if (dot(normal, normal) < 0.25) normal = vec3(0.0, 1.0, 0.0);
    scene = vec4(linear, 1.0);
    material = vec4(linear, float(wlMaterial + 1) / 255.0);
    normalLight = vec4(encodeNormal(normal), lights);
    properties = vec4(ao, 0.0, 0.0, 1.0);
}
