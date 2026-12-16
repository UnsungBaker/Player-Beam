#pragma once

#include "mod/SignatureScanner.h"

#include <cstdint>
#include <string>
#include <string_view>

namespace player_beam {

inline constexpr std::string_view kExpectedGameBuildId =
    "c49cfa3e05869104c8915406b8865945b9d9c8a7";

SignatureMatch findGameSignature(std::string_view pattern, std::uintptr_t& address);
bool getLoadedGameBuildId(std::string& buildId);

} // namespace player_beam
