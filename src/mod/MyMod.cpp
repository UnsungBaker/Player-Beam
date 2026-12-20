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
    self.getLogger().debug("Loading Player Beam (diagnostic-only build)...");

    std::error_code ec;
    std::filesystem::create_directories(self.getDataDir(), ec);
    if (ec) {
        self.getLogger().error("Failed to create data directory {}: {}",
                               self.getDataDir().string(), ec.message());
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

    getSelf().getLogger().info("Diagnostic-only Player Beam loaded; no game hooks are enabled");
    return true;
}

bool PlayerBeamMod::enable() {
    auto &self = getSelf();
    self.getLogger().debug("Enabling Player Beam (diagnostic-only build)...");
    if (!mConfig.enabled) {
        self.getLogger().info("Player Beam is disabled in config");
        return true;
    }

    self.getLogger().info(
        "Diagnostic-only test: lifecycle/config smoke test only; renderer hooks are intentionally disabled");
    return true;
}

bool PlayerBeamMod::disable() {
    getSelf().getLogger().debug("Disabling Player Beam (diagnostic-only build)...");
    return true;
}

bool PlayerBeamMod::unload() {
    getSelf().getLogger().debug("Unloading Player Beam (diagnostic-only build)...");
    mConfigFile.reset();
    return true;
}

} // namespace player_beam
