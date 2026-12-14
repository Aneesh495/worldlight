# Worldlight preview

Original shader, optional masonry relief resource pack, a Fabric client mod with a local 12-station showcase, and the optional local-world datapack.

Install with Minecraft Java 1.21.1, Java 21, Fabric Loader 0.16.14, Iris 1.8.8 and Sodium 0.6.13. Fabric API 0.116.19+1.21.1 is required for the showcase mod. Installation steps, test scope and shader switches are in the repository README.

This preview fixes a GLSL identifier rejected by Mesa, avoids redundant water ray projection and zero-contribution shading, checks the actual loaded Fabric JAR, and adds independent cave-light and reload-memory checks. The release notes identify the exact measurements that completed. Long-duration reload and edit stability, additional hardware and platform compatibility, calibrated visual artifact thresholds, GPU-memory measurements, and offscreen indirect transport remain open.
