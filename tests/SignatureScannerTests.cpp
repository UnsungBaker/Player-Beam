#include "mod/SignatureScanner.h"
#include "mod/GameSignatures.h"

#include <array>
#include <cassert>
#include <cstdint>

int main() {
    using namespace player_beam;

    const auto signature = compileSignature("AA ? CC 10");
    assert(signature.valid);
    assert(signature.bytes.size() == 4);

    std::array<std::uint8_t, 9> memory{0, 0xAA, 0x11, 0xCC, 0x10, 0, 0xAA, 0x22, 0xCC};
    std::size_t offset = 99;
    assert(findUniqueSignature(memory, signature, offset) == SignatureMatch::Unique);
    assert(offset == 1);

    const std::array<std::uint8_t, 4> duplicate{0xAA, 0, 0xCC, 0x10};
    assert(findUniqueSignature(duplicate, signature, offset) == SignatureMatch::Unique);
    assert(offset == 0);

    const std::array<std::uint8_t, 8> ambiguous{0xAA, 1, 0xCC, 0x10, 0xAA, 2, 0xCC, 0x10};
    assert(findUniqueSignature(ambiguous, signature, offset) == SignatureMatch::Ambiguous);
    assert(offset == 0);

    assert(!compileSignature("AA GG").valid);
    assert(!compileSignature("AA 100").valid);
    assert(!compileSignature("").valid);

    const auto tooLong = compileSignature("AA BB CC DD EE");
    assert(findUniqueSignature(duplicate, tooLong, offset) == SignatureMatch::Missing);
    const std::array<std::string_view, 8> gamePatterns{
        game_signatures::RenderLevel,
        game_signatures::NormalTick,
        game_signatures::TessellatorBegin,
        game_signatures::TessellatorColor,
        game_signatures::TessellatorVertex,
        game_signatures::MeshHelpersRenderMeshImmediately2,
        game_signatures::ActorIsPlayer,
        game_signatures::ActorFetchNearbyActorsSorted,
    };
    for (const auto pattern : gamePatterns) {
        const auto compiled = compileSignature(pattern);
        assert(compiled.valid);
        assert(!compiled.bytes.empty());
    }


    // ARM64 function signatures are instruction-aligned. The runtime scanner
    // must ignore byte-identical patterns at unaligned addresses.
    const auto alignedPattern = compileSignature("AA BB CC DD");
    const std::array<std::uint8_t, 9> alignedMemory{0, 0xAA, 0xBB, 0xCC, 0xDD, 0, 0xAA, 0xBB, 0xCC};
    assert(findUniqueSignatureAligned(alignedMemory, alignedPattern, 0, 4, offset) == SignatureMatch::Unique);
    assert(offset == 0);
    const std::array<std::uint8_t, 8> unalignedOnly{0, 0xAA, 0xBB, 0xCC, 0xDD, 0, 0, 0};
    assert(findUniqueSignatureAligned(unalignedOnly, alignedPattern, 0, 4, offset) == SignatureMatch::Missing);
    const std::array<std::uint8_t, 12> twoAligned{0xAA, 0xBB, 0xCC, 0xDD, 0, 0, 0, 0, 0xAA, 0xBB, 0xCC, 0xDD};
    assert(findUniqueSignatureAligned(twoAligned, alignedPattern, 0, 4, offset) == SignatureMatch::Ambiguous);

    return 0;
}
