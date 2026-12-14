#ifndef WORLDLIGHT_INDIRECT
#define WORLDLIGHT_INDIRECT
#include "/lib/math.glsl"
#include "/lib/space.glsl"
#include "/lib/sun.glsl"

struct Indirect {
    vec3 bounce;
    float contact;
};

const vec2 taps[6] = vec2[6](
    vec2(1.0, 0.0), vec2(-1.0, 0.0), vec2(0.50, 0.866),
    vec2(-0.50, -0.866), vec2(0.50, -0.866), vec2(-0.50, 0.866)
);

Indirect evaluateIndirect(sampler2D depth, sampler2D albedo, sampler2D normalLight,
                          vec2 uv, vec3 eye, vec3 worldNormal, vec2 receiverLight, vec3 sun) {
    Indirect result = Indirect(vec3(0.0), 1.0);
#if defined(WL_CONTACT) || defined(WL_BOUNCE)
    if (-eye.z > 45.0) return result;
    vec3 n = toViewDirection(worldNormal);
    float radiusInPixels = clamp(viewHeight * 0.44 / max(1.6, -eye.z), 3.0, 22.0);
    vec2 pixel = radiusInPixels / vec2(viewWidth, viewHeight);
    float obscurance = 0.0;
    for (int i = 0; i < 6; ++i) {
        vec2 sampleUv = uv + taps[i] * pixel * (0.64 + float(i % 2) * 0.36);
        if (!insideUV(sampleUv)) continue;
        float z = texture(depth, sampleUv).x;
        if (z >= 0.999999) continue;
        vec3 delta = viewPoint(sampleUv, z) - eye;
        float distance2 = dot(delta, delta);
        float distance = sqrt(distance2);
        if (distance < 0.065 || distance > 2.4) continue;
        vec3 toward = delta / distance;
        float cosReceiver = sat(dot(n, toward) - 0.095);
        if (cosReceiver <= 0.0) continue;
        float reach = (1.0 - smoothstep(0.45, 2.4, distance));
#ifdef WL_CONTACT
        obscurance += cosReceiver * reach / (1.0 + 1.75 * distance2);
#endif
#ifdef WL_BOUNCE
        vec4 emitter = texture(albedo, sampleUv);
        if (emitter.a <= 0.002) continue;
        vec4 donor = texture(normalLight, sampleUv);
        vec3 donorNormal = decodeNormal(donor.xy);
        float cosEmitter = sat(dot(toViewDirection(donorNormal), -toward));
        if (cosEmitter <= 0.0) continue;
        float skyAgreement = 1.0 - smoothstep(0.08, 0.30, donor.w - receiverLight.y);
        float blockAgreement = 1.0 - smoothstep(0.10, 0.43, donor.z - receiverLight.x);
        float weight = 0.13 * cosReceiver * cosEmitter * reach / (1.0 + 2.0 * distance2);
        vec3 source = skyDiffuse(min(donor.w, receiverLight.y + 0.12), donorNormal, sun) * skyAgreement +
                      blockDiffuse(min(donor.z, receiverLight.x + 0.25)) * blockAgreement;
        result.bounce += emitter.rgb * min(source, vec3(0.85)) * weight;
#endif
    }
    float fade = 1.0 - smoothstep(22.0, 45.0, -eye.z);
    result.contact = max(0.57, 1.0 - 0.19 * obscurance * fade);
    result.bounce = min(result.bounce, vec3(0.16)) * fade;
#endif
    return result;
}
#endif
