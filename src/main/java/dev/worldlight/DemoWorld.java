package dev.worldlight;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.Screen;
import net.minecraft.entity.Entity;
import net.minecraft.resource.DataConfiguration;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.integrated.IntegratedServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.WorldSavePath;
import net.minecraft.util.math.Box;
import net.minecraft.world.Difficulty;
import net.minecraft.world.GameMode;
import net.minecraft.world.GameRules;
import net.minecraft.world.gen.GeneratorOptions;
import net.minecraft.world.gen.WorldPresets;
import net.minecraft.world.level.LevelInfo;

final class DemoWorld {
    static final long SEED = 714203155L;
    static final String NAME = "Worldlight Showcase";
    static final String SAVE = "worldlight-showcase-v1";
    static final String BENCH_SAVE = "worldlight-measurement-v1";
    private static final byte[] SOURCE = Route.resource("world.mcfunction", 32_768);
    static final String FIXTURE = Route.sha256(SOURCE);
    private static final List<String> COMMANDS = new String(SOURCE, StandardCharsets.UTF_8).lines()
        .map(String::strip).filter(line -> !line.isEmpty() && !line.startsWith("#")).toList();

    private DemoWorld() {}

    static void open(MinecraftClient client, Screen parent, boolean capture) {
        String saveId = capture ? BENCH_SAVE : SAVE;
        var loader = client.createIntegratedServerLoader();
        if (client.getLevelStorage().levelExists(saveId)) {
            loader.start(saveId, () -> client.setScreen(parent));
            return;
        }
        GameRules rules = new GameRules();
        rules.get(GameRules.DO_MOB_SPAWNING).set(false, null);
        rules.get(GameRules.DO_DAYLIGHT_CYCLE).set(false, null);
        rules.get(GameRules.DO_WEATHER_CYCLE).set(false, null);
        rules.get(GameRules.RANDOM_TICK_SPEED).set(0, null);
        rules.get(GameRules.SPAWN_CHUNK_RADIUS).set(2, null);
        LevelInfo level = new LevelInfo(NAME, GameMode.CREATIVE, false, Difficulty.PEACEFUL, true, rules, DataConfiguration.SAFE_MODE);
        loader.createAndStart(saveId, level, new GeneratorOptions(SEED, true, false), WorldPresets::createDemoOptions, parent);
    }

    static boolean isShowcase(IntegratedServer server) {
        if (server == null || server.isRemote() || !NAME.equals(server.getSaveProperties().getLevelName())) return false;
        Path directory = server.getSavePath(WorldSavePath.ROOT).toAbsolutePath().normalize().getFileName();
        if (directory == null || !(directory.toString().equals(SAVE) || directory.toString().equals(BENCH_SAVE))) {
            return false;
        }
        ServerWorld world = server.getOverworld();
        return world != null && world.getSeed() == SEED;
    }

    static CompletableFuture<Boolean> prepare(IntegratedServer server, String user) {
        return server.submit(() -> {
            if (!isShowcase(server)) throw new IllegalStateException("Showcase world identity did not match");
            Path root = server.getSavePath(WorldSavePath.ROOT);
            Path marker = root.resolve("worldlight-fixture-v1.txt");
            if (Files.isRegularFile(marker)) {
                try {
                    if (FIXTURE.equals(Files.readString(marker).strip())) return false;
                    throw new IllegalStateException("Existing showcase uses a different fixture revision");
                } catch (IOException e) {
                    throw new IllegalStateException("Could not read showcase marker", e);
                }
            }
            ServerWorld world = server.getOverworld();
            for (int x = -4; x <= 3; x++) {
                for (int z = -3; z <= 2; z++) world.getChunk(x, z);
            }
            ServerCommandSource source = server.getCommandSource().withWorld(world).withSilent();
            for (Entity actor : world.getOtherEntities(null, new Box(-5, 104, 4, 9, 111, 13),
                    entity -> entity.getCommandTags().contains("worldlight_actor"))) {
                actor.discard();
            }
            for (String command : COMMANDS) server.getCommandManager().executeWithPrefix(source, command);
            try {
                Path temporary = Files.createTempFile(root, ".worldlight-fixture-", ".tmp");
                try {
                    Files.writeString(temporary, FIXTURE + "\n");
                    Files.move(temporary, marker, StandardCopyOption.ATOMIC_MOVE);
                } finally {
                    Files.deleteIfExists(temporary);
                }
            } catch (IOException e) {
                throw new IllegalStateException("Could not persist showcase marker", e);
            }
            ServerPlayerEntity player = server.getPlayerManager().getPlayer(user);
            if (player != null) player.sendMessage(Text.literal("Worldlight ready. Press J to tour the showcase."), false);
            Worldlight.LOG.info("WORLDLIGHT_FIXTURE seed={} digest={} commands={}", SEED, FIXTURE, COMMANDS.size());
            return true;
        });
    }

    static CompletableFuture<Void> activate(IntegratedServer server, String user, Route.Station station) {
        return server.submit(() -> {
            ServerWorld world = server.getOverworld();
            world.setTimeOfDay(station.time());
            world.setWeather(station.rain() ? 0 : 1000000, station.rain() ? 1000000 : 0, station.rain(), false);
            ServerPlayerEntity player = server.getPlayerManager().getPlayer(user);
            if (player == null) throw new IllegalStateException("Showcase player unloaded");
            player.getAbilities().flying = true;
            player.sendAbilitiesUpdate();
            player.teleport(world, station.x(), station.y(), station.z(), station.yaw(), station.pitch());
            String block = station.action().equals("edit") ? "minecraft:sea_lantern" : "minecraft:chiseled_stone_bricks";
            server.getCommandManager().executeWithPrefix(server.getCommandSource().withSilent(),
                "setblock -40 106 22 " + block);
        });
    }

    static void animate(IntegratedServer server, double progress) {
        server.execute(() -> {
            ServerWorld world = server.getOverworld();
            double x = -2.0 + 6.0 * progress;
            for (Entity actor : world.getOtherEntities(null, new Box(-5, 104, 4, 9, 111, 13),
                    entity -> entity.getCommandTags().contains("worldlight_actor"))) {
                actor.refreshPositionAndAngles(x, 105.0, 9.0, (float) (33.0 * progress), 0.0f);
            }
        });
    }
}
