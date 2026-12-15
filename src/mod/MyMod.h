#pragma once

#include <optional>

#include "mod/Config.h"
#include <pl/Mod.hpp>

namespace player_beam {

class PlayerBeamMod {
public:
    static PlayerBeamMod &instance();

    PlayerBeamMod();

    [[nodiscard]] ll::mod::NativeMod &getSelf() const { return mSelf; }

    bool load();
    bool enable();
    bool disable();
    bool unload();

private:
    ll::mod::NativeMod &mSelf;
    ModConfig mConfig;
    std::optional<pl::config::ConfigFile<ModConfig>> mConfigFile;
};

} // namespace player_beam
