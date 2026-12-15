#pragma once

#include "mod/SignatureScanner.h"

#include <cstdint>
#include <string_view>

namespace player_beam {

// Scans readable executable PT_LOAD segments of the loaded libminecraftpe.so.
// Returns Unique only when exactly one match exists across the entire library.
SignatureMatch findGameSignature(std::string_view pattern, std::uintptr_t& address);

} // namespace player_beam
