# Reproduce and recover

## 1. Look at the first live frame

Run `make demo`, then select **Worldlight Showcase**. The [client initializer](../src/main/java/dev/worldlight/Worldlight.java) waits for the integrated server's [fixture preparation](../src/main/java/dev/worldlight/DemoWorld.java). Press J to reach the harbor. In the Iris UI, switch between Low and Core and return to the same camera position. Set exposure under **Display** if you want to tune it for your monitor. Normal launcher profiles offer the same in-game controls.

## 2. Follow a surface through the passes

At the colored glass station, inspect the receiving floor and change the shadow profile in Iris. The [shadow pass](../shaderpack/shaders/shadow.fsh) writes thin transmission. [The visibility lookup](../shaderpack/shaders/lib/shadow_sample.glsl) checks opaque occlusion first. [Deferred](../shaderpack/shaders/deferred.fsh) combines the resulting colored direct term with the local lightmap. Underwater, the [forward water pass](../shaderpack/shaders/lib/water.glsl) samples the lit opaque image and clamps each trace to a fixed budget.

## 3. Observe block and light invalidation

Visit **torch cave** and then **edited light** with J. Those stations use the same camera, time and weather. The server swaps a chiseled stone brick for a sea lantern using the normal block update path. The [route](../src/main/resources/worldlight/demo/route.csv) defines both poses. The [capture](../src/main/java/dev/worldlight/Capture.java) reads the final block and records it beside the exact frame intervals. The [verifier](../tools/evidence.py) rejects a mismatched block and independently replays the percentiles.

## 4. Diagnose a capture or install failure

Read the stage's `.client.log` and `failure.txt` first. The [launcher](../tools/capture.py) retains failed instance state in a unique folder under `run/`. Repeat using a new output path after resolving the error. When Iris cannot load a parser or shader, check that the versions match the README and remove and replace Worldlight's ZIP via the shader selection screen. Select **Low** for a reduced GPU path or disable the shader through Iris for ordinary rendering. Existing showcase saves can be moved aside through Minecraft's world browser. Create another showcase so the fixture is rebuilt without changing the original save.

## Standalone assets and replay

Use `python3 tools/release_check.py /path/to/published-assets` for package and rebuilt-original-byte checks. Use `python3 tools/capture.py core /path/to/capture --assets /path/to/published-assets` to launch the provided Fabric JAR and both provided ZIPs through the production client. Use the release tag's source checkout. `make verify EVIDENCE=/path/to/campaign` replays an existing baseline/Core pair without relaunching Minecraft. A changed or missing file must produce a verification failure.

A fixture or capture error leaves the world and output in separate directories. Make uses normal Minecraft world APIs in a local process. Manual recording can use F2, and only the scripted capture qualifies for the timed comparison.

## Hardware and measurement

Keep background rendering and screen settings steady during a campaign. The default window request is 960×540 logical pixels, which produces a 1920×1080 framebuffer on the tested Retina profile. Always read the actual framebuffer dimensions in the result. Sampled Java heap and resident memory are available. This capture interface exposes no per-process VRAM measurement on the tested Apple unified-memory path. The current runbook has no Windows, Linux desktop or Distant Horizons support claim.

## Reload and edit campaign

Run `make soak PROFILE=core CAPTURE_DIR=build/core-soak SOAK_SECONDS=7200` for the two-hour workload. The normal camera route runs first. Churn alternates two blocks in the cave and forces an Iris unload and reload every other cycle. The client records the observed block, elapsed time, render completions and sampled heap for each cycle. The launcher retains process RSS alongside it. Use `SOAK_SECONDS=24` to check the same transition sequence on a newly installed profile. A short result is a diagnostic.

## Linux integration and loaded JAR identity

The manually dispatched **Linux software render smoke** workflow starts the pinned client under Xvfb using Mesa llvmpipe. It captures and verifies all twelve scenes at 480×270 and checks the fixed cave light edit. The frame clocks from this software path do not qualify for the Apple M2 timing gate.

The production launcher uses the supplied release JAR as its only Worldlight mod when invoked with `--assets`. The running Fabric loader identifies and hashes the JAR it loaded. `python3 tools/evidence.py verify /path/to/campaign --jar /path/to/worldlight-client.jar` binds that observation to the supplied release artifact.

For a two-hour run the verifier requires at least 228 observed transitions with no gap over 65 seconds. It compares the p90 RSS during minutes 5 through 15 with the p90 of the last ten minutes and allows up to 256 MiB of growth. It checks that the RSS sampling spans the run with adequate coverage. Short runs remain diagnostics.

To run the exact preview on a standard Ubuntu runner and require a full durability result, dispatch the same workflow with a release tag.

```sh
gh workflow run linux-render.yml --ref main -f source_ref=v0.1.0-preview.6 -f soak_seconds=7200
```

The workflow checks out the supplied source tag, builds the JAR and verifies its digest in the running client. It retains the capture and report as a workflow artifact. The Linux job uses the Google-hosted Maven Central mirror to avoid runner rate limiting. [Google Cloud Maven Central mirror](https://docs.cloud.google.com/docs/buildpacks/java#google-cloud-hosted-maven-central-mirror)

For reload memory diagnostics on the pinned preview 6 client, select a campaign in **Attribute reload memory**.

```sh
gh workflow run reload-attribution.yml --ref main -f campaign=reload-mechanism
gh workflow run reload-attribution.yml --ref main -f campaign=shader-pack
```

The first campaign compares edit-only, unload/reapply and single-reapply runs. The second compares stock Worldlight Core with a final-pass-only shader pack using the same single-reapply mod build. Both use twelve minutes of live churn at 480×270 on Mesa llvmpipe. Their artifacts preserve the process RSS samples, HotSpot native memory snapshots, Linux memory-map summaries, and logs confirming the active shader pack reloads. HotSpot's snapshots cover JVM-managed memory. [Java 21 Native Memory Tracking](https://docs.oracle.com/en/java/javase/21/vm/native-memory-tracking.html)
