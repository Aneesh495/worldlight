# Acceptance evidence index

Record raw artifacts, source commit, route and fixture digests in each campaign. The source tree carries the reproducible tests and frozen thresholds. Published evidence and the rendered frame report carry observed timings.

| Requirement | Implementation and evidence | Status at release staging |
| --- | --- | --- |
| Pinned client with twelve scenes | `tools/capture.py`, route, and screenshot and log series | Live M2 pilot completed. Source-bound rerun required. |
| Shader variants | `make verify-shaders`; runtime compiles through Iris and the actual driver | Source variants covered. High and Low require separate runtime observations. |
| Independent render fixtures | `tests/test_render_contract.py` | Source tests. Scene-by-scene quantitative artifact thresholds remain open. |
| Matched frame intervals and memory | `make bench`, `make frame-report` | Bound one GPU and pixel size per campaign. GPU memory telemetry and other machine configurations remain open. |
| Two-hour reload and world edit churn | Render attachment histories and normal block invalidation | Unverified. |
| Actual bevel geometry | `tools/geometry.py`, model fixtures, optional resource pack | Model geometry checked. Detailed rebake and distance performance remain open. |
| Reprojection | `lib/history.glsl` under High | Basic path. Cuts, live resize, reload and adversarial ghosting remain open. |
| Full offscreen indirect transport | Visible surface estimate in `lib/indirect.glsl` | Unimplemented. |
| Package/replay | `tools/release_check.py`, hosted release workflow, `--assets` | Release approval follows exact asset verification. |
| Negative controls | `tools/evidence.py negative` | Uses a valid real campaign. Requires matched baseline and Core runs. |
| Windows, Linux, related mods | Product runtime scope excludes claims beyond observed platforms | Unverified. |
| Repository scale minimums | Meaningful source milestones | Brief's original production line and commit minimums remain unmet. |
