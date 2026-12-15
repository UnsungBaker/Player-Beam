#include "mod/GameSignatureDiagnostics.h"

#include "mod/GameSignatureScanner.h"
#include "mod/GameSignatures.h"

#include <array>
#include <string_view>

namespace player_beam {
namespace {

struct SignatureEntry {
    std::string_view name;
    std::string_view pattern;
};

constexpr std::array<SignatureEntry, 8> kSignatures{{
    {"RenderLevel", game_signatures::RenderLevel},
    {"NormalTick", game_signatures::NormalTick},
    {"TessellatorBegin", game_signatures::TessellatorBegin},
    {"TessellatorColor", game_signatures::TessellatorColor},
    {"TessellatorVertex", game_signatures::TessellatorVertex},
    {"MeshHelpersRenderMeshImmediately2", game_signatures::MeshHelpersRenderMeshImmediately2},
    {"ActorIsPlayer", game_signatures::ActorIsPlayer},
    {"ActorFetchNearbyActorsSorted", game_signatures::ActorFetchNearbyActorsSorted},
}};

} // namespace

SignatureDiagnostics inspectGameSignatures() {
    SignatureDiagnostics result;
    for (const auto& entry : kSignatures) {
        // Validate each pattern before scanning so malformed signatures are
        // reported separately from valid patterns that simply do not match.
        const auto compiled = compileSignature(entry.pattern);
        if (!compiled.valid) {
            ++result.invalid;
            continue;
        }

        std::uintptr_t address = 0;
        switch (findGameSignature(entry.pattern, address)) {
        case SignatureMatch::Unique:
            ++result.unique;
            break;
        case SignatureMatch::Missing:
            ++result.missing;
            break;
        case SignatureMatch::Ambiguous:
            ++result.ambiguous;
            break;
        }
        // A resolved address is intentionally not retained or invoked here.
    }
    return result;
}

} // namespace player_beam
