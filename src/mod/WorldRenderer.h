#pragma once

#include "mod/Config.h"

namespace player_beam {

// Installs the render and local-player tick hooks only when every required
// Bedrock signature resolves uniquely. Returns false without partial hooks.
bool startWorldRenderer(const ModConfig& config);
void stopWorldRenderer();

} // namespace player_beam
