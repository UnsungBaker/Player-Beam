#pragma once

#include <array>
#include <cmath>

namespace player_beam {

struct BoxVec3 {
    float x;
    float y;
    float z;
};

struct BoxSegment {
    BoxVec3 from;
    BoxVec3 to;
};

struct ActorBounds {
    BoxVec3 min;
    BoxVec3 max;
};

inline bool makePlayerBoxEdges(const ActorBounds& bounds, float width,
                               std::array<BoxSegment, 12>& edges) {
    if (!std::isfinite(width) || width <= 0.0f) return false;
    if (!std::isfinite(bounds.min.x) || !std::isfinite(bounds.min.y) ||
        !std::isfinite(bounds.min.z) || !std::isfinite(bounds.max.x) ||
        !std::isfinite(bounds.max.y) || !std::isfinite(bounds.max.z)) return false;
    if (bounds.max.y <= bounds.min.y) return false;

    const float half = width * 0.5f;
    const float centerX = (bounds.min.x + bounds.max.x) * 0.5f;
    const float centerZ = (bounds.min.z + bounds.max.z) * 0.5f;
    const float minX = centerX - half;
    const float maxX = centerX + half;
    const float minZ = centerZ - half;
    const float maxZ = centerZ + half;
    const float minY = bounds.min.y;
    const float maxY = bounds.max.y;

    const BoxVec3 bottomA{minX, minY, minZ};
    const BoxVec3 bottomB{maxX, minY, minZ};
    const BoxVec3 bottomC{maxX, minY, maxZ};
    const BoxVec3 bottomD{minX, minY, maxZ};
    const BoxVec3 topA{minX, maxY, minZ};
    const BoxVec3 topB{maxX, maxY, minZ};
    const BoxVec3 topC{maxX, maxY, maxZ};
    const BoxVec3 topD{minX, maxY, maxZ};

    edges = {{
        {bottomA, bottomB}, {bottomB, bottomC},
        {bottomC, bottomD}, {bottomD, bottomA},
        {topA, topB}, {topB, topC},
        {topC, topD}, {topD, topA},
        {bottomA, topA}, {bottomB, topB},
        {bottomC, topC}, {bottomD, topD}
    }};
    return true;
}

} // namespace player_beam
