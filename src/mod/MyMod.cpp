#include "mod/MyMod.h"
#include "mod/WorldRenderer.h"
#include "mod/GameSignatureScanner.h"
#include "mod/GameSignatureDiagnostics.h"

#include <filesystem>
#include <string>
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
    mRendererCancel.store(false, std::memory_order_release);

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

    if (mRendererThread.joinable()) {
        self.getLogger().warn("Player Beam renderer startup thread is already active");
        return true;
    }

    mRendererCancel.store(false, std::memory_order_release);
    const ModConfig config = mConfig;
    mRendererThread = std::thread([this, config] {
        auto &logger = getSelf().getLogger();
        std::string buildId;
        if (!getLoadedGameBuildId(buildId)) {
            logger.error("Player Beam could not read the loaded libminecraftpe.so Build ID; hooks were not installed");
            return;
        }
        logger.info("Loaded libminecraftpe.so Build ID: {}", buildId);
        if (buildId != kExpectedGameBuildId) {
            logger.error("Unsupported Bedrock binary. Expected Build ID {}, got {}; renderer hooks were not installed",
                         kExpectedGameBuildId, buildId);
            logger.warn("Running read-only signature diagnostics for this unrecognized binary; no hooks will be installed");
            const auto diagnostics = inspectGameSignatures();
            logger.info("Player Beam signature diagnostics: {} unique, {} missing, {} ambiguous, {} invalid",
                        diagnostics.unique, diagnostics.missing,
                        diagnostics.ambiguous, diagnostics.invalid);
            return;
        }
        logger.info("Verified Bedrock 1.26.70.3 binary; resolving render signatures in background...");
        if (startWorldRenderer(config, mRendererCancel)) {
            logger.info("Player Beam renderer hooks are active");
        } else if (mRendererCancel.load(std::memory_order_acquire)) {
            logger.info("Player Beam renderer startup was cancelled");
        } else {
            logger.error("Player Beam renderer could not start: one or more signatures or hooks failed");
        }
    });

    self.getLogger().info(
        "Player Beam renderer startup scheduled (box width: {}, color: {}, line thickness: {})",
        mConfig.boxWidth, mConfig.boxColor, mConfig.lineThickness);
    return true;
}

bool PlayerBeamMod::disable() {
    getSelf().getLogger().debug("Disabling Player Beam...");
    mRendererCancel.store(true, std::memory_order_release);
    if (mRendererThread.joinable()) {
        mRendererThread.join();
    }
    stopWorldRenderer();
    return true;
}

bool PlayerBeamMod::unload() {
    getSelf().getLogger().debug("Unloading Player Beam...");
    disable();
    mConfigFile.reset();
    return true;
}

} // namespace player_beam
