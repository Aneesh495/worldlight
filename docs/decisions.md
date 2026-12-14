# Architecture decisions

| ID | Decision and tradeoff |
| --- | --- |
| 01 | Pin Minecraft 1.21.1, Fabric 0.16.14, Iris 1.8.8 and Sodium 0.6.13. This makes driver and scene comparisons repeatable and leaves newer client versions outside the compatibility claim. |
| 02 | Write GLSL 330 compatibility entry points and use Iris's patcher. This keeps the shader pack portable to the host's Apple OpenGL 4.1 path and avoids compute features that host lacks. |
| 03 | Store the albedo, material identity, normal, light and AO in explicit G-buffer attachments. Deferred effects can reason about game semantics, at the cost of attachment traffic. |
| 04 | Keep the voxel skylight and block light as inputs. Sky access gates daytime radiance and warmth follows the existing torch propagation. Hands, weather and opaque scene lighting share the input mapping. |
| 05 | Allocate one stabilized directional shadow partition. Two depth planes handle stained-glass transmission, with a documented fade at the partition edge. Cascades add cost and remain an extension. |
| 06 | Sample a bounded screen neighborhood for lighting. This provides a local visual contribution with no chunk extraction, GPU voxel storage or offscreen access. |
| 07 | Limit temporal filtering to High's diffuse bounce. Keep instantaneous albedo, visibility and direct lighting. A bounded clamp reduces the consequence of a motion rejection miss. |
| 08 | Preserve an immutable opaque scene copy for water. Refraction checks opaque depth behind the water and trace failure uses a sky or local-water approximation. |
| 09 | Use existing resource-model cullfaces for real bevel geometry. The project only replaces three named masonry models. Their drops, collision and world representation stay with Minecraft. |
| 10 | Use an author-controlled local save and legal integrated-server operations for the route. Ordinary multiplayer and singleplayer renders use the shader as installed without demo mutations. |
| 11 | Time render returns with a monotonic clock and independently sample process RSS. These are end-to-end frame intervals and memory observations. GPU stage timings require a separate profiler. |
| 12 | Release original ZIPs and a remapped Fabric JAR. Hosted draft staging can check all file digests and hold publication until the correct evidence and test outcome are attached. |
