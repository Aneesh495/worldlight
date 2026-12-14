# Architecture

Worldlight targets Iris on Minecraft 1.21.1 with the OpenGL 3.3 compatibility shader syntax that Iris translates for the core driver. The client integration handles a dedicated local save, route playback, and observations. Iris manages render targets, shadow traversal, and world material IDs. Sodium owns chunk submissions and vanilla owns light progression and game state.

## The opaque path

[Terrain](../shaderpack/shaders/gbuffers_terrain.fsh) evaluates the bound block atlas and consumes baked tint. Sampled alpha controls cutout coverage. The albedo write excludes light. The separate AO channel carries the game vertex alpha for terrain only. Other G-buffer programs apply entity hit tint and handle entity alpha. The encoded targets below are read only after opaque rendering.

| Input or target | Payload |
| --- | --- |
| Terrain `mc_Entity` | Original material class in the block mapping. IDs 11 through 19 are opaque material groups, 21 is water, and 22 is glass. |
| `colortex0` | Linear scene color. Deferred shading flips its side. Forward passes write the new side and final reads it. |
| `colortex1` | RGBA8 linear albedo, with `(id + 1) / 255` in alpha and zero reserved for an uncovered pixel. |
| `colortex2` | Octahedral world-space normal and separately normalized block and sky light. |
| `colortex3` | Ambient-occlusion factor from the vanilla terrain vertex. |
| `depthtex0` | Opaque depth consumed by deferred. Iris updates this depth later, so forward water uses the opaque copy. |
| `colortex4` | Lit opaque reference, including sky. Water reads it using depth from `depthtex1`. |
| `colortex5/6` | Optional High-history radiance and linear view depth, plus normal, material group, and lighting signature. |

The inverse projection maps OpenGL window depth to view coordinates, with the visible view hemisphere at negative Z. The inverse model-view maps view points to camera-relative world coordinates. Normal vectors use the rotation part. Relief and water use camera-relative positions plus a wrapped world origin. Frequencies that use the origin are periodic on its 4096-block wrap. The driver and Iris still expose positions as float values, so the world-border case requires measured evidence.

## Lighting and materials

- **Shadows.** One orthographic map follows Iris's sun or moon and uses separate opaque and translucent depth. The shadow receiver checks opaque occlusion before glass or water color. A shared projected-origin correction aligns generator and receiver to the same texel grid. A normal bias, slope bias, 3×3 filter and bounded partition fade control aliasing. This is a single near partition, followed by a smooth unshadowed far field.
- **Atmosphere.** Rayleigh-shaped scattering, a forward lobe, distinct solar and lunar radiance, overcast light and analytic aerial extinction run in linear space. The cloud plane is a continuous world-space density field with a near-horizon and altitude fade. The preview keeps cloud shadows and above-cloud volume outside its atmospheric model.
- **Materials.** A block group and texel brightness drive roughness, metalness, porosity and emission. The microfacet direct term shares the same Schlick reflectance across its diffuse and specular terms. Analytic gradients add a distance-faded normal perturbation. The relief resource pack adds rotated panels and rims directly to the baked block geometry.
- **Wetness.** Iris's smoothed wetness multiplies skylight access and upward orientation. A fixed world-space field pools some of the film. Wet areas darken and become smoother. Covered roofs and cave faces use their own lightmap samples.
- **Indirect.** Six depth-neighborhood taps estimate contact shading and a small RGB bounce between surfaces already visible to the client. A front-facing, close donor and conservative lightmap agreement are required. The world traversal and storage stay with Minecraft and Iris. Hidden or offscreen emissive transport remains an open feature.
- **Water.** Bounded world-space wave gradients perturb the surface. Refraction rejects intersections in front of the water. A two-vector Fresnel/attenuation split combines depth-dependent transmission, water color and a bounded view-space ray. The ray falls back to sky or local water light when the screen cannot resolve the hit.
- **Forward layers.** The separate Iris translucent, weather, and particle programs preserve the atlas's alpha and implement forward lighting. They draw in Iris's supported order. The main water surface composes the opaque reference in linear space. Glass-only layers retain alpha blending. Stacked refraction and distant translucent sorting remain limited by the available depth and render order.
- **Output.** Linear values use an explicit exposure and luminance-based shoulder, followed by the sRGB transfer and sub-quantization dithering. The Nether and End have a passthrough layout and require separate real validation.

## History discipline

Core and Low clear transient targets every frame. High reprojects only the small indirect radiance term using the prior camera and camera matrices. It rejects samples at viewport edges, behind the previous eye, after large translation, frame stalls or FOV changes and after normal, material, linear depth or lighting mismatches. The old value stays inside a narrow band around the new estimate. Edited blocks still use the game lightmap and render updates in the current frame. World change and reload isolation rely on Iris rebuilding pipeline attachments. A two-hour churn campaign is open.

## Geometry and chunk boundaries

The three opted-in masonry blocks retain their full six-faced base cube and use five small relief elements per visible face. Sloped strips extend up to 0.52 model units. All extra quads share the parent face's culling rule. This reduces emission into hidden chunk interiors and keeps Minecraft's collision representation intact. The resource pack uses the normal block-model rebuild path on reload. Geometry stays fixed across distance; the shader's material-normal detail fades between 9 and 32 blocks. Distance-dependent relief mesh substitution is open.

## Capture boundary

The local server constructs the fixture, sets time and weather, teleports the creative player, and edits one block. The client waits for the correct game state and records real render completions. A second process samples Java process RSS. The verifier compares two launches using the same source, scene, camera, machine settings and resource pack. A checksum binds exact files. The verifier replays frame calculations and the source contracts. It cannot attest that an unrelated third party never re-rendered or forged an entire internally consistent bundle.

[Decisions](decisions.md) · [Editable diagrams](diagrams/) · [Recovery and walkthroughs](runbook.md)
