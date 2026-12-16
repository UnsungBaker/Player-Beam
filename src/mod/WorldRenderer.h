#pragma once

#include "mod/Config.h"

#include <atomic>

namespace player_beam {

// Installs render and local-player tick hooks only when every required
// Bedrock signature resolves uniquely. Resolution runs on a worker thread
// and checks cancellation between scans.
bool startWorldRenderer(const ModConfig& config, const std::atomic<bool>& cancel);
void stopWorldRenderer();

} // namespace player_beam
