#include "mod/MyMod.h"
#include "mod/GameSignatureDiagnostics.h"
#include "mod/WorldRenderer.h"

#include <filesystem>
#include <pl/Mod.hpp>

namespace player_beam {

PlayerBeamMod &PlayerBeamMod::instance() {
    static PlayerBeamMod instance;
    return instance;
}

PlayerBeamMod::PlayerBeamMod() : mSelf(*ll::mod::NativeMod::current()) {}

bool PlayerBeamMod::load() {
    auto &self = getSelf();
    self.getLogger().debug("Loading Player Beam...");

    std::error_code ec;
    std::filesystem::create_directories(self.getDataDir(), ec);
    if (ec) {
        self.getLogger().error("Failed to create data directory {}: {}", self.getDataDir().string(),
                               ec.message());
        return false;
    }

    std::filesystem::create_directories(self.getConfigDir(), ec);
    if (ec) {
        self.getLogger().error("Failed to create config directory {}: {}",
                               self.getConfigDir().string(), ec.message());
        return false;
    }

    mConfigFile.emplace();
    if (!mConfigFile->load()) {
        self.getLogger().warn("Failed to load Player Beam config");
        return false;
    }
    mConfig = mConfigFile->value();

    self.getLogger().info("Loaded Player Beam from {}", self.getModDir().string());
    return true;
}

bool PlayerBeamMod::enable() {
    auto &self = getSelf();
    self.getLogger().debug("Enabling Player Beam...");
    if (!mConfig.enabled) {
        self.getLogger().info("Player Beam is disabled in config");
        return true;
    }

    self.getLogger().info(
        "Player Beam settings loaded (box width: {}, color: {}, line thickness: {})",
        mConfig.boxWidth, mConfig.boxColor, mConfig.lineThickness);

    self.getLogger().info("Checking Bedrock 1.26.70 render signatures (read-only)...");
    const auto diagnostics = inspectGameSignatures();
    self.getLogger().info(
        "Signature scan: {} unique, {} missing, {} ambiguous, {} invalid",
        diagnostics.unique, diagnostics.missing, diagnostics.ambiguous, diagnostics.invalid);
    if (diagnostics.unique != 8) {
        self.getLogger().warn(
            "Renderer remains disabled: all 8 signatures must resolve uniquely before hooks can be installed");
        return true;
    }

    if (startWorldRenderer(mConfig)) {
        self.getLogger().info("Player box world-render hooks installed");
    } else {
        self.getLogger().warn(
            "Player box renderer was not installed; no partial hooks were kept");
    }
    return true;
}

bool PlayerBeamMod::disable() {
    getSelf().getLogger().debug("Disabling Player Beam...");
    stopWorldRenderer();
    return true;
}

bool PlayerBeamMod::unload() {
    getSelf().getLogger().debug("Unloading Player Beam...");
    stopWorldRenderer();
    mConfigFile.reset();
    return true;
}

} // namespace player_beam
