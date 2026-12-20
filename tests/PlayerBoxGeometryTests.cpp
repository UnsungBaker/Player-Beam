#include "mod/PlayerBoxGeometry.h"

#include <cassert>
#include <cmath>
#include <limits>

int main() {
    using namespace player_beam;

    std::array<BoxSegment, 12> edges{};
    const ActorBounds player{{10.0f, 64.0f, -4.0f}, {10.6f, 65.8f, -3.4f}};
    assert(makePlayerBoxEdges(player, 1.2f, edges));

    const float expectedMinX = 9.7f;
    const float expectedMaxX = 10.9f;
    const float expectedMinZ = -4.3f;
    const float expectedMaxZ = -3.1f;
    assert(std::fabs(edges[0].from.x - expectedMinX) < 0.0001f);
    assert(std::fabs(edges[0].to.x - expectedMaxX) < 0.0001f);
    assert(std::fabs(edges[0].from.z - expectedMinZ) < 0.0001f);
    assert(std::fabs(edges[1].to.z - expectedMaxZ) < 0.0001f);
    assert(std::fabs(edges[8].from.y - 64.0f) < 0.0001f);
    assert(std::fabs(edges[8].to.y - 65.8f) < 0.0001f);

    assert(!makePlayerBoxEdges(player, 0.0f, edges));
    assert(!makePlayerBoxEdges(player, std::numeric_limits<float>::infinity(), edges));

    const ActorBounds invalid{{0.0f, 4.0f, 0.0f}, {1.0f, 3.0f, 1.0f}};
    assert(!makePlayerBoxEdges(invalid, 1.2f, edges));

    std::array<BoxSegment, 5> marker{};
    assert(makeEntityWaypointMarker(player, marker));
    assert(std::fabs(marker[0].from.x - 10.3f) < 0.0001f);
    assert(std::fabs(marker[0].from.y - 64.06f) < 0.0001f);
    assert(std::fabs(marker[0].from.z - (-3.88f)) < 0.0001f);
    assert(std::fabs(marker[4].to.y - 64.42f) < 0.0001f);
    assert(!makeEntityWaypointMarker(invalid, marker));

    return 0;
}
