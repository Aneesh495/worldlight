# Worldlight

Worldlight adds directional and stained-glass shadows, an atmospheric sky, wet surfaces, water refraction and reflections, and warmer cave lighting to Minecraft Java Edition. An optional resource pack adds raised bevels to three masonry blocks. The optional Fabric client adds a singleplayer showcase with a 12-station tour and a repeatable frame capture.

The current [GitHub prerelease](https://github.com/Aneesh495/worldlight/releases/tag/v0.1.0-preview.6) includes source-bound screenshots and an independently verified 12-scene Ubuntu software-rendering run. Frame-time qualification on Apple M2 remains open.

## Install

1. Create a Minecraft Java **1.21.1** Fabric installation with **Java 21**, Fabric Loader **0.16.14**, Iris **1.8.8**, and Sodium **0.6.13**. Add Fabric API **0.116.19+1.21.1** if you want the client mod.
2. Put `Worldlight-Shader.zip` in the profile's `shaderpacks` folder. In Minecraft, open **Options → Video Settings → Shader Packs**, select Worldlight, and apply.
3. Optionally put `Worldlight-Relief.zip` in `resourcepacks` and enable it from **Options → Resource Packs**. The block appearance changes while collisions, drops and resource IDs follow vanilla.
4. Optionally put `worldlight-client.jar` in `mods`, restart, and open **Worldlight Showcase** at the title screen. Press **J** and **K** to move between stations. The mod creates its own local save and leaves ordinary worlds alone.

Select **Low** if you want to cut GPU workload. **Core** adds a shadow map, clouds, near-surface lighting and water rays. **High** uses a denser shadow map, longer reflection rays and short temporal filtering. Disable the shader from Iris to fall back to the ordinary renderer. The separate `Worldlight-Demo.zip` is an optional operator datapack for a disposable local world. Its install function constructs the fixture at fixed coordinates.

## Build and reproduce

On macOS or Linux, use Java 21, Python 3.12 or newer, Make, and glslang. On macOS with Homebrew Java, set `JAVA_HOME` to the installed JDK's `Contents/Home`.

```sh
make doctor
make bootstrap
make test build
make demo
```

```sh
make bench EVIDENCE=build/evidence
make frame-report EVIDENCE=build/evidence
make acceptance EVIDENCE=build/fresh-evidence
```

`make bench` launches the remapped client twice in isolated profiles and retains unaltered Minecraft screenshots, raw render intervals and RSS. Its baseline is Iris and Sodium with the shader disabled. Escape stops a capture. Choose an unused evidence path for each new run. A verified campaign requires a clean checkout at the recorded source.

Read the [architecture and render contracts](docs/architecture.md), [experiment plan](docs/experiment.json), [gate index](docs/gates.md), and [reproduction and recovery guide](docs/runbook.md). Find original assets and dependency terms in the [source registry](docs/registry.md).

Worldlight is independent of and unaffiliated with Mojang and Microsoft. The downloads contain original shaders, the optional mod, a resource pack, and showcase functions. Minecraft, its original textures and other prerequisite mods are acquired through their own channels. [Minecraft Usage Guidelines](https://www.minecraft.net/en-us/usage-guidelines)
