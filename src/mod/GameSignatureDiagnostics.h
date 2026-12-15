#pragma once

namespace player_beam {

struct SignatureDiagnostics {
    unsigned unique{};
    unsigned missing{};
    unsigned ambiguous{};
    unsigned invalid{};
};

// Performs a one-shot, read-only scan of the current Minecraft process.
// It never installs hooks or calls the resolved addresses.
SignatureDiagnostics inspectGameSignatures();

} // namespace player_beam
