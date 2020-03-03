# Acceptance evidence index

Record raw artifacts, source commit, route and fixture digests in each campaign. The source tree carries the reproducible tests and frozen thresholds. Published evidence and the rendered frame report carry observed timings.

| Requirement | Implementation and evidence | Status at release staging |
| --- | --- | --- |
| Pinned client with twelve scenes | `tools/capture.py`, route, and screenshot and log series | Matched 12-station M2 production captures published with preview 3. See each release for its own rerun. |
| Shader variants | `make verify-shaders`; runtime compiles through Iris and the actual driver | All tiers have run on the pinned Apple driver. See release notes for the independently checked scopes. |
| Independent render fixtures | `tests/test_render_contract.py` | The fixed cave camera now has independent PNG luma limits for darkness and the light edit. Wider artifact challenges remain open. |
| Matched frame intervals and memory | `make bench`, `make frame-report` | Bound one GPU and pixel size per campaign. GPU memory telemetry and other machine configurations remain open. |
| Two-hour reload and world edit churn | [Published Linux durability report](https://github.com/Aneesh495/worldlight/releases/download/v0.1.0-preview.6/DURABILITY-REPORT.json) | The run completed 240 block changes and 120 reloads. RSS p90 grew by 985 MiB against the 256 MiB limit. The memory gate failed on Mesa llvmpipe. |
| Actual bevel geometry | `tools/geometry.py`, model fixtures, optional resource pack | Model geometry checked. Detailed rebake and distance performance remain open. |
| Reprojection | `lib/history.glsl` under High | Basic path. Cuts, live resize, reload and adversarial ghosting remain open. |
| Full offscreen indirect transport | Visible surface estimate in `lib/indirect.glsl` | Unimplemented. |
| Package/replay | `tools/release_check.py`, hosted release workflow, `--assets` | Release approval follows exact asset verification. |
| Negative controls | `tools/evidence.py negative` | Uses a valid real campaign. Requires matched baseline and Core runs. |
| Windows, Linux, related mods | [Linux software smoke](https://github.com/Aneesh495/worldlight/actions/runs/49232036490) | Ubuntu Mesa llvmpipe rendered all 12 scenes with preview 6 at 480×270. Windows and Linux hardware GPU driver parity remain open. |
| Repository scale minimums | Meaningful source milestones | Brief's original production line and commit minimums remain unmet. |

The 12-minute Linux diagnostic measured RSS p90 growth of 12.29 MiB for edits alone, 65.25 MiB for a single Iris reapply and 111.61 MiB for unload followed by reapply. Each run completed 24 edits. Both reload runs recorded 12 active shader pack loads in the runtime log. Java heap commitment was flat in all three cases. The growth tracked anonymous process memory. The responsible allocator and hardware-driver behavior remain open. [Diagnostic report](https://github.com/Aneesh495/worldlight/releases/download/v0.1.0-preview.6/RELOAD-DIAGNOSTIC-REPORT.json), [Raw evidence](https://github.com/Aneesh495/worldlight/releases/download/v0.1.0-preview.6/Worldlight-Reload-Diagnostic-Evidence.zip)

A second 12-minute Linux experiment used the same single-reapply JAR, 24 edits and 12 active shader reloads in each run. RSS p90 grew by 68.73 MiB with Worldlight Core and 3.66 MiB with the final-pass-only control pack. This reproduces the Worldlight Core growth on Mesa llvmpipe and links its magnitude to shader-pack workload under the tested configuration. The specific pass or native allocator remains unidentified. [Shader control report](https://github.com/Aneesh495/worldlight/releases/download/v0.1.0-preview.6/SHADER-RELOAD-CONTROL-REPORT.json), [Raw evidence](https://github.com/Aneesh495/worldlight/releases/download/v0.1.0-preview.6/Worldlight-Shader-Reload-Control-Evidence.zip)
