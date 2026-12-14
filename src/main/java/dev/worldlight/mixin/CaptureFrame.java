package dev.worldlight.mixin;

import dev.worldlight.Worldlight;
import net.minecraft.client.MinecraftClient;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(MinecraftClient.class)
abstract class CaptureFrame {
    @Inject(method = "render", at = @At("TAIL"))
    private void worldlightRecordFrame(boolean tick, CallbackInfo callback) {
        Worldlight.frameEnded((MinecraftClient) (Object) this);
    }
}
