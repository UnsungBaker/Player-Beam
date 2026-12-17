#include "mod/GameSignatureScanner.h"
#include "mod/GameSignatures_1_26_71_1.h"

#include <cassert>
#include <string_view>

int main() {
    using namespace player_beam;

    // The target profile is research-only. Do not open this gate until the
    // target callback, actor enumeration, ownership, and render ABIs are proven.
    constexpr std::string_view targetBuildId =
        "fe42af0577971740c92ff18cd32978ef4287d824";
    static_assert(kExpectedGameBuildId != targetBuildId,
                  "Do not enable 1.26.71.1 before the ABI audit is complete");

    namespace target = game_signatures::bedrock_1_26_71_1;
    assert(!target::RenderLevel.empty());
    assert(!target::NormalTick.empty());
    assert(!target::TessellatorBegin.empty());
    assert(!target::TessellatorColor.empty());
    assert(!target::TessellatorVertex.empty());
    assert(!target::MeshHelpersRenderMeshImmediately2.empty());
    assert(!target::MaterialGroupCommon.empty());

    return 0;
}
