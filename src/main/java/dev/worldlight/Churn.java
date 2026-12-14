package dev.worldlight;

import java.io.IOException;
import java.lang.management.ManagementFactory;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.MinecraftClient;
import net.minecraft.registry.Registries;
import net.minecraft.util.math.BlockPos;

final class Churn {
    private static final long SECOND = 1_000_000_000L;
    private static final BlockPos EDIT = new BlockPos(-40, 106, 22);

    private final long duration;
    private final long interval;
    private final long start;
    private final Path rows;
    private CompletableFuture<Void> update;
    private long lastCycle;
    private int frames;
    private int completed;
    private boolean reloaded;

    Churn(Path root, int seconds) throws IOException {
        this.duration = seconds * SECOND;
        this.interval = (seconds <= 120 ? 8 : 30) * SECOND;
        this.start = System.nanoTime();
        this.rows = root.resolve("churn.csv");
        Files.writeString(rows, "cycle,elapsed_ns,block,shader_reloaded,frames,heap_used_bytes\n",
            StandardOpenOption.CREATE_NEW);
    }

    void frame() { frames++; }

    boolean tick(MinecraftClient client) throws IOException {
        long now = System.nanoTime();
        long elapsed = now - start;
        if (!DemoWorld.isShowcase(client.getServer()) || client.world == null || client.player == null) {
            throw new IllegalStateException("Churn lost the isolated showcase world");
        }
        if (elapsed > duration + 60 * SECOND) throw new IllegalStateException("Churn deadline exceeded");
        if (update == null) {
            if (elapsed >= duration && completed >= 2) {
                Worldlight.LOG.info("WORLDLIGHT_CHURN_COMPLETE cycles={} elapsed_ns={}", completed, elapsed);
                return true;
            }
            if (completed == 0 || now - lastCycle >= interval) begin(client, now);
            return false;
        }
        if (!update.isDone()) return false;
        update.join();
        String block = Registries.BLOCK.getId(client.world.getBlockState(EDIT).getBlock()).toString();
        String expected = completed % 2 == 0 ? "minecraft:chiseled_stone_bricks" : "minecraft:sea_lantern";
        if (!block.equals(expected) || frames < 2) {
            if (now - lastCycle > 15 * SECOND) throw new IllegalStateException("Churn edit or render did not arrive");
            return false;
        }
        if (!Capture.irisActive()) throw new IllegalStateException("Iris failed to restore the active shader");
        long heap = ManagementFactory.getMemoryMXBean().getHeapMemoryUsage().getUsed();
        String row = (completed + 1) + "," + elapsed + "," + block + "," + reloaded + "," + frames + "," + heap;
        Files.writeString(rows, row + "\n", StandardOpenOption.APPEND);
        Worldlight.LOG.info("WORLDLIGHT_CHURN_CYCLE {}", row);
        completed++;
        update = null;
        return false;
    }

    private void begin(MinecraftClient client, long now) {
        lastCycle = now;
        frames = 0;
        reloaded = completed % 2 == 1;
        if (reloaded) reloadIris();
        String name = completed % 2 == 0 ? "torch-cave" : "edited-light";
        Route.Station station = Worldlight.ROUTE.stations().stream().filter(row -> row.name().equals(name))
            .findFirst().orElseThrow();
        update = DemoWorld.activate(client.getServer(), client.getSession().getUsername(), station);
    }

    private static void reloadIris() {
        try {
            Class<?> api = Class.forName("net.irisshaders.iris.api.v0.IrisApi");
            Class<?> configType = Class.forName("net.irisshaders.iris.api.v0.IrisApiConfig");
            Object instance = api.getMethod("getInstance").invoke(null);
            Object config = api.getMethod("getConfig").invoke(instance);
            Method apply = configType.getMethod("setShadersEnabledAndApply", boolean.class);
            apply.invoke(config, false);
            apply.invoke(config, true);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Iris API could not reload the shader", e);
        }
    }
}
