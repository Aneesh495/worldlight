package dev.worldlight;

import net.fabricmc.api.ClientModInitializer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public final class Worldlight implements ClientModInitializer {
    static final Logger LOG = LoggerFactory.getLogger("Worldlight");

    @Override
    public void onInitializeClient() {
        LOG.info("Worldlight client initialized");
    }
}
