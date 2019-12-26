package dev.worldlight;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import java.io.IOException;
import java.io.OutputStream;
import java.lang.management.ManagementFactory;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.util.ScreenshotRecorder;
import net.minecraft.registry.Registries;
import net.minecraft.util.math.BlockPos;
import org.lwjgl.glfw.GLFW;
import org.lwjgl.opengl.GL11;

final class Capture {
    private static final long SECOND = 1_000_000_000L;
    private static final long SAMPLE_TIME = 2 * SECOND;
    private static final int MAX_FRAMES = 2000;
    private static final Gson JSON = new GsonBuilder().setPrettyPrinting().create();

    private final Path output;
    private final String profile;
    private final String source;
    private final String packDigest;
    private final String reliefDigest;
    private final int soakSeconds;
    private final String startedAt = Instant.now().toString();
    private final long started = System.nanoTime();
    private final long[] frames = new long[MAX_FRAMES];
    private final List<Map<String, Object>> records = new ArrayList<>();

    private String loadedJarDigest;
    private boolean opened;
    private boolean finished;
    private boolean sampling;
    private int stationIndex;
    private int count;
    private long warmupSince;
    private long sampleStart;
    private long previousFrame;
    private CompletableFuture<Void> transition;
    private Churn churn;

    private Capture(Path output, String profile, String source, String packDigest, String reliefDigest, int soakSeconds) {
        this.output = output;
        this.profile = profile;
        this.source = source;
        this.packDigest = packDigest;
        this.reliefDigest = reliefDigest;
        this.soakSeconds = soakSeconds;
    }

    static Capture requested() {
        String directory = System.getProperty("worldlight.capture.directory", "");
        if (directory.isEmpty()) return null;
        String profile = System.getProperty("worldlight.capture.profile", "");
        String source = System.getProperty("worldlight.capture.source", "");
        String packDigest = System.getProperty("worldlight.capture.pack", "");
        String reliefDigest = System.getProperty("worldlight.capture.relief", "");
        if (!List.of("baseline", "low", "core", "high").contains(profile) ||
                !source.matches("[0-9a-f]{40}") || !packDigest.matches("[0-9a-f]{64}") || !reliefDigest.matches("[0-9a-f]{64}")) {
            throw new IllegalArgumentException("Capture requires a valid profile, source SHA and shader archive hash");
        }
        int soak = Integer.parseInt(System.getProperty("worldlight.capture.soak", "0"));
        if (soak != 0 && (soak < 20 || soak > 7200 || profile.equals("baseline"))) {
            throw new IllegalArgumentException("Soak requires 20 to 7200 seconds with a shader profile");
        }
        return new Capture(Path.of(directory).toAbsolutePath(), profile, source, packDigest, reliefDigest, soak);
    }

    void tick(MinecraftClient client, CompletableFuture<Boolean> fixture) {
        if (finished) return;
        try {
            if (opened && GLFW.glfwGetKey(client.getWindow().getHandle(), GLFW.GLFW_KEY_ESCAPE) == GLFW.GLFW_PRESS) throw new IllegalStateException("Capture cancelled");
            if (churn != null) {
                if (churn.tick(client)) complete(client);
                return;
            }
            if (System.nanoTime() - started > 360 * SECOND) throw new IllegalStateException("Capture deadline exceeded");
            if (!opened && client.currentScreen instanceof TitleScreen) {
                opened = true;
                Files.createDirectory(output);
                loadedJarDigest = captureJarIdentity();
                write(output.resolve("pid.txt"), ProcessHandle.current().pid() + "\n");
                client.options.hudHidden = true;
                client.options.setPerspective(Perspective.FIRST_PERSON);
                DemoWorld.open(client, client.currentScreen, true);
                return;
            }
            if (client.world == null || client.player == null || fixture == null || !fixture.isDone()) return;
            fixture.join();
            if (transition == null) {
                transition = DemoWorld.activate(client.getServer(), client.getSession().getUsername(), station());
                warmupSince = 0;
                Worldlight.LOG.info("WORLDLIGHT_STATION profile={} name={} index={}", profile, station().name(), stationIndex);
                return;
            }
            if (!transition.isDone()) return;
            transition.join();
            if (!sceneReady(client)) {
                warmupSince = 0;
                sampling = false;
                count = 0;
                return;
            }
            long now = System.nanoTime();
            if (warmupSince == 0) warmupSince = now;
            long warmup = SECOND * (station().rain() || stationIndex == 6 ? 6 : 3);
            if (!sampling && now - warmupSince >= warmup) {
                if (irisActive() != !profile.equals("baseline")) throw new IllegalStateException("Iris active state did not match capture profile");
                sampling = true;
                previousFrame = now;
                sampleStart = now;
            }
            if (sampling && station().action().equals("move")) {
                DemoWorld.animate(client.getServer(), Math.min(1.0, (double) (now - sampleStart) / SAMPLE_TIME));
            }
        } catch (IOException | RuntimeException e) {
            fail(client, e);
        }
    }

    void frame(MinecraftClient client) {
        if (finished || client.world == null || client.currentScreen != null) return;
        if (churn != null) churn.frame();
        if (!sampling) return;
        long now = System.nanoTime();
        long interval = now - previousFrame;
        previousFrame = now;
        if (interval <= 0) return;
        try {
            if (count == MAX_FRAMES) throw new IllegalStateException("Frame buffer capacity exceeded");
            frames[count++] = interval;
            if (now - sampleStart >= SAMPLE_TIME) saveStation(client, now - sampleStart);
        } catch (IOException | RuntimeException e) {
            fail(client, e);
        }
    }

    private Route.Station station() { return Worldlight.ROUTE.stations().get(stationIndex); }

    private boolean sceneReady(MinecraftClient client) {
        Route.Station station = station();
        double distance = client.player.squaredDistanceTo(station.x(), station.y(), station.z());
        float rain = client.world.getRainGradient(1.0f);
        boolean weatherReady = station.rain() ? rain >= 0.90f : rain <= 0.02f;
        return client.currentScreen == null && distance < 0.15 &&
               Math.abs(client.player.getPitch() - station.pitch()) < 0.2 &&
               Math.abs(Math.IEEEremainder(client.player.getYaw() - station.yaw(), 360)) < 0.2 &&
               client.world.getTimeOfDay() == station.time() && weatherReady;
    }

    static boolean irisActive() {
        if (!FabricLoader.getInstance().isModLoaded("iris")) return false;
        try {
            Class<?> api = Class.forName("net.irisshaders.iris.api.v0.IrisApi");
            Object instance = api.getMethod("getInstance").invoke(null);
            return (Boolean) api.getMethod("isShaderPackInUse").invoke(instance);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Could not query Iris API 0", e);
        }
    }

    private void saveStation(MinecraftClient client, long elapsed) throws IOException {
        if (count < 15 || !sceneReady(client)) throw new IllegalStateException("Insufficient valid frames");
        Route.Station station = station();
        sampling = false;
        String base = station.name();
        long[] samples = Arrays.copyOf(frames, count);
        StringBuilder csv = new StringBuilder("frame,interval_ns\n");
        for (int index = 0; index < samples.length; ++index) {
            csv.append(index + 1).append(',').append(samples[index]).append('\n');
        }
        write(output.resolve(base + ".csv"), csv.toString());
        int width;
        int height;
        Path temporary = Files.createTempFile(output, ".capture-", ".png");
        try (var image = ScreenshotRecorder.takeScreenshot(client.getFramebuffer())) {
            width = image.getWidth();
            height = image.getHeight();
            image.writeTo(temporary);
            Files.move(temporary, output.resolve(base + ".png"), StandardCopyOption.ATOMIC_MOVE);
        } finally {
            Files.deleteIfExists(temporary);
        }

        Arrays.sort(samples);
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("station", base);
        row.put("samples", samples.length);
        row.put("sample_elapsed_ns", elapsed);
        row.put("p50_ns", percentile(samples, 0.50));
        row.put("p95_ns", percentile(samples, 0.95));
        row.put("p99_ns", percentile(samples, 0.99));
        row.put("width", width);
        row.put("height", height);
        row.put("x", client.player.getX());
        row.put("y", client.player.getY());
        row.put("z", client.player.getZ());
        row.put("yaw", client.player.getYaw());
        row.put("pitch", client.player.getPitch());
        row.put("time", client.world.getTimeOfDay());
        row.put("rain", client.world.getRainGradient(1.0f));
        row.put("iris_active", irisActive());
        row.put("edit_block", Registries.BLOCK.getId(client.world.getBlockState(new BlockPos(-40, 106, 22)).getBlock()).toString());
        row.put("heap_used_bytes", ManagementFactory.getMemoryMXBean().getHeapMemoryUsage().getUsed());
        records.add(row);
        Worldlight.LOG.info("WORLDLIGHT_CAPTURE profile={} station={} frames={} framebuffer={}x{} p95_ns={}",
            profile, base, count, width, height, row.get("p95_ns"));

        stationIndex++;
        count = 0;
        transition = null;
        if (stationIndex == Worldlight.ROUTE.stations().size()) {
            if (soakSeconds == 0) complete(client);
            else churn = new Churn(output, soakSeconds);
        }
    }

    private static long percentile(long[] sorted, double q) {
        return sorted[(int) Math.ceil(q * sorted.length) - 1];
    }

    private void complete(MinecraftClient client) throws IOException {
        Map<String, Object> run = new LinkedHashMap<>();
        run.put("schema", 1);
        run.put("source", source);
        run.put("relief_enabled", client.getResourcePackManager().getEnabledIds().contains("file/Worldlight-Relief.zip"));
        run.put("shader_pack_sha256", packDigest);
        run.put("worldlight_jar_sha256", loadedJarDigest);
        run.put("relief_pack_sha256", reliefDigest);
        run.put("profile", profile);
        run.put("soak_seconds", soakSeconds);
        run.put("seed", DemoWorld.SEED);
        run.put("fixture_sha256", DemoWorld.FIXTURE);
        run.put("route_sha256", Worldlight.ROUTE.digest());
        run.put("started_at", startedAt);
        run.put("duration_ns", System.nanoTime() - started);
        run.put("pid", ProcessHandle.current().pid());
        run.put("minecraft", version("minecraft"));
        run.put("fabricloader", version("fabricloader"));
        run.put("fabric-api", version("fabric-api"));
        run.put("iris", version("iris"));
        run.put("sodium", version("sodium"));
        run.put("java", System.getProperty("java.runtime.version"));
        run.put("os", System.getProperty("os.name") + " " + System.getProperty("os.version"));
        run.put("arch", System.getProperty("os.arch"));
        run.put("gl_vendor", GL11.glGetString(GL11.GL_VENDOR));
        run.put("gl_renderer", GL11.glGetString(GL11.GL_RENDERER));
        run.put("gl_version", GL11.glGetString(GL11.GL_VERSION));
        run.put("view_distance", client.options.getClampedViewDistance());
        run.put("simulation_distance", client.options.getSimulationDistance().getValue());
        run.put("max_fps_setting", client.options.getMaxFps().getValue());
        run.put("vsync", client.options.getEnableVsync().getValue());
        run.put("fov", client.options.getFov().getValue());
        run.put("stages", records);
        write(output.resolve("run.json"), JSON.toJson(run) + "\n");
        Worldlight.LOG.info("WORLDLIGHT_COMPLETE profile={} stages={} shader_sha256={}", profile, records.size(), packDigest);
        finished = true;
        client.scheduleStop();
    }

    private static String captureJarIdentity() throws IOException {
        FabricLoader loader = FabricLoader.getInstance();
        var origins = loader.getModContainer("worldlight").orElseThrow().getOrigin().getPaths();
        String expected = System.getProperty("worldlight.capture.jar", "");
        if (expected.isEmpty() && loader.isDevelopmentEnvironment()) return null;
        if (origins.size() != 1 || !Files.isRegularFile(origins.getFirst()) ||
                Files.size(origins.getFirst()) > 8_000_000) {
            throw new IllegalStateException("Capture requires one bounded production Worldlight JAR");
        }
        MessageDigest digest;
        try {
            digest = MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
        try (var input = new DigestInputStream(Files.newInputStream(origins.getFirst()), digest)) {
            input.transferTo(OutputStream.nullOutputStream());
        }
        String observed = HexFormat.of().formatHex(digest.digest());
        if (!expected.isEmpty() && !expected.equals(observed)) {
            throw new IllegalStateException("The loaded Worldlight JAR differs from the requested release asset");
        }
        Worldlight.LOG.info("WORLDLIGHT_JAR sha256={}", observed);
        return observed;
    }

    private static String version(String mod) {
        return FabricLoader.getInstance().getModContainer(mod).orElseThrow().getMetadata().getVersion().getFriendlyString();
    }

    private void fail(MinecraftClient client, Exception error) {
        sampling = false;
        finished = true;
        Worldlight.LOG.error("WORLDLIGHT_CAPTURE_FAILED profile={} station={}", profile, stationIndex, error);
        if (Files.isDirectory(output)) {
            try {
                write(output.resolve("failure.txt"), String.format(Locale.ROOT, "%d: %s%n", stationIndex, error));
            } catch (IOException secondary) {
                Worldlight.LOG.error("Could not retain capture failure", secondary);
            }
        }
        client.scheduleStop();
    }

    private static void write(Path target, String data) throws IOException {
        Path temporary = Files.createTempFile(target.getParent(), ".worldlight-", ".tmp");
        try {
            Files.writeString(temporary, data, StandardCharsets.UTF_8);
            Files.move(temporary, target, StandardCopyOption.ATOMIC_MOVE);
        } finally {
            Files.deleteIfExists(temporary);
        }
    }
}
