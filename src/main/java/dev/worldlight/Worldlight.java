package dev.worldlight;

import java.util.concurrent.CompletableFuture;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.screen.v1.ScreenEvents;
import net.fabricmc.fabric.api.client.screen.v1.Screens;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.TitleScreen;
import net.minecraft.client.gui.widget.ButtonWidget;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.util.InputUtil;
import net.minecraft.text.Text;
import org.lwjgl.glfw.GLFW;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class Worldlight implements ClientModInitializer {
    static final Logger LOG = LoggerFactory.getLogger("Worldlight");
    static final Route ROUTE = Route.load();
    private static Capture capture;
    private CompletableFuture<Boolean> fixture;
    private int routeIndex = -1;
    private boolean reportedFixtureFailure;

    @Override
    public void onInitializeClient() {
        KeyBinding next = register("next", GLFW.GLFW_KEY_J);
        KeyBinding previous = register("previous", GLFW.GLFW_KEY_K);
        capture = Capture.requested();
        ScreenEvents.AFTER_INIT.register((client, screen, width, height) -> {
            if (screen instanceof TitleScreen && capture == null) {
                Screens.getButtons(screen).add(ButtonWidget.builder(Text.translatable("worldlight.showcase"),
                    button -> DemoWorld.open(client, screen, false))
                    .dimensions(6, height - 29, 118, 20).build());
            }
        });
        ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> {
            if (DemoWorld.isShowcase(client.getServer())) {
                fixture = DemoWorld.prepare(client.getServer(), client.getSession().getUsername());
                routeIndex = -1;
                reportedFixtureFailure = false;
            }
        });
        ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> fixture = null);
        ClientTickEvents.END_CLIENT_TICK.register(client -> {
            if (capture != null) capture.tick(client, fixture);
            if (fixture != null && fixture.isCompletedExceptionally() && !reportedFixtureFailure) {
                reportedFixtureFailure = true;
                fixture.whenComplete((result, error) -> LOG.error("Showcase preparation failed", error));
                if (client.player != null) client.player.sendMessage(
                    Text.literal("Showcase preparation failed. Check latest.log."), false);
            }
            while (next.wasPressed()) visit(client, 1);
            while (previous.wasPressed()) visit(client, -1);
        });
        LOG.info("Worldlight client initialized");
    }

    private static KeyBinding register(String direction, int key) {
        return KeyBindingHelper.registerKeyBinding(new KeyBinding(
            "key.worldlight." + direction, InputUtil.Type.KEYSYM, key, "key.categories.worldlight"));
    }

    private void visit(MinecraftClient client, int direction) {
        if (capture != null || client.player == null || !DemoWorld.isShowcase(client.getServer()) ||
                fixture == null || !fixture.isDone() || fixture.isCompletedExceptionally()) return;
        routeIndex = Math.floorMod(routeIndex + direction, ROUTE.stations().size());
        Route.Station station = ROUTE.stations().get(routeIndex);
        DemoWorld.activate(client.getServer(), client.getSession().getUsername(), station)
            .exceptionally(error -> { LOG.error("Could not activate {}", station.name(), error); return null; });
        client.player.sendMessage(Text.literal(station.name().replace('-', ' ')), true);
    }

    public static void frameEnded(MinecraftClient client) {
        if (capture != null) capture.frame(client);
    }
}
