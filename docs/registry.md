# Source and asset registry

| Input | Identity and use | Redistribution |
| --- | --- | --- |
| GLSL and shader configuration | Authored under `shaderpack/shaders`; shader formats follow the Iris documentation. | MIT. |
| Showcase and route | Original structure blueprint and camera script in `src/main/resources/worldlight/demo`. The seed is shared between runs. | MIT. A release ships functions and scene definitions. |
| Relief geometry and texture | `tools/geometry.py` generates 3 original textures and the geometry files. Models name the installed Minecraft atlas for base faces. | MIT for authored output. Minecraft textured atlas files are absent. |
| Minecraft Java Edition | 1.21.1, downloaded through Fabric Loom for development. Java 21 is required by this project. | Mojang license. Game binaries and original assets are excluded from Worldlight. |
| Fabric | Loader 0.16.14, API 0.116.19+1.21.1, Yarn 1.21.1+build.3 and Loom 1.10.5. Hooks, mappings and builds. | Used as external dependencies. Review upstream Fabric licenses. |
| Iris and Sodium | Iris 1.8.8 (`zsoi0dso`) with Sodium 0.6.13 (`u1OEbNKx`), both for Fabric 1.21.1. | Installed separately through their upstream releases. |
| Iris development parser | jcpp 1.4.14, glsl-transformer 2.0.1 and antlr-runtime 4.13.1 supplement Loom's dev runtime remapping. | Excluded from Worldlight artifacts. Stock Iris supplies the production dependencies. |
| Gradle wrapper | 8.13, checked distribution SHA-256 in wrapper properties. | Upstream Gradle files under Apache-2.0. |
| Verification | Python standard library, glslang, and optional Graphviz for diagram rendering. | Verifier and written fixtures are MIT. |

Minecraft usage terms and compatibility APIs are documented by the upstream projects. [Minecraft EULA](https://www.minecraft.net/en-us/eula), [Fabric documentation](https://docs.fabricmc.net/develop/), [Iris shader reference](https://shaders.properties/current/reference/overview/), [Sodium releases](https://modrinth.com/mod/sodium/versions?g=1.21.1)
