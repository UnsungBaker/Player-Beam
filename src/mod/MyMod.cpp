#include "mod/MyMod.h"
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

    // Signature scanning previously ran synchronously from enable(), which
    // is called on the launch/UI thread by this loader. The 1.26.70 scan
    // stalled that thread long enough to trigger Android's ANR watchdog.
    // Keep the mod loadable while the scanner is redesigned to run safely
    // off-thread and the renderer's lifecycle is made asynchronous.
    self.getLogger().warn(
        "Player Beam renderer is temporarily disabled: non-blocking signature resolution is pending");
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
