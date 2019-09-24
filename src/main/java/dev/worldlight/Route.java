package dev.worldlight;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.List;

record Route(List<Station> stations, String digest) {
    record Station(String name, double x, double y, double z, float yaw, float pitch,
                   int time, boolean rain, String action) {}

    static Route load() {
        byte[] bytes = resource("route.csv", 16_384);
        List<Station> stations = new ArrayList<>();
        String source = new String(bytes, StandardCharsets.UTF_8);
        for (String line : source.lines().skip(1).toList()) {
            String[] fields = line.split(",", -1);
            if (fields.length != 9 || !fields[0].matches("[a-z][a-z-]+")) {
                throw new IllegalStateException("Invalid showcase row: " + line);
            }
            stations.add(new Station(fields[0], Double.parseDouble(fields[1]), Double.parseDouble(fields[2]),
                Double.parseDouble(fields[3]), Float.parseFloat(fields[4]), Float.parseFloat(fields[5]),
                Integer.parseInt(fields[6]), Boolean.parseBoolean(fields[7]), fields[8]));
        }
        if (stations.isEmpty() || stations.size() > 32) {
            throw new IllegalStateException("Invalid showcase station count");
        }
        return new Route(List.copyOf(stations), sha256(bytes));
    }

    static byte[] resource(String name, int limit) {
        try (InputStream input = Route.class.getResourceAsStream("/worldlight/demo/" + name)) {
            if (input == null) throw new IllegalStateException("Missing showcase resource " + name);
            byte[] bytes = input.readNBytes(limit + 1);
            if (bytes.length > limit) throw new IllegalStateException("Oversized showcase resource " + name);
            return bytes;
        } catch (IOException e) {
            throw new IllegalStateException("Reading showcase resource " + name, e);
        }
    }

    static String sha256(byte[] bytes) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
