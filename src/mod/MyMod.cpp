#include "mod/MyMod.h"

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

    self.getLogger().info("Loaded Player Beam from {}", self.getSelf().getModDir().string());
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
    return true;
}

bool PlayerBeamMod::disable() {
    getSelf().getLogger().debug("Disabling Player Beam...");
    return true;
}

bool PlayerBeamMod::unload() {
    getSelf().getLogger().debug("Unloading Player Beam...");
    mConfigFile.reset();
    return true;
}

} // namespace player_beam
