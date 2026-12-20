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

inline bool validActorBounds(const ActorBounds& bounds) {
    return std::isfinite(bounds.min.x) && std::isfinite(bounds.min.y) &&
           std::isfinite(bounds.min.z) && std::isfinite(bounds.max.x) &&
           std::isfinite(bounds.max.y) && std::isfinite(bounds.max.z) &&
           bounds.max.x > bounds.min.x && bounds.max.y > bounds.min.y &&
           bounds.max.z > bounds.min.z;
}

inline bool makePlayerBoxEdges(const ActorBounds& bounds, float width,
                               std::array<BoxSegment, 12>& edges) {
    if (!std::isfinite(width) || width <= 0.0f || !validActorBounds(bounds)) {
        return false;
    }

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

inline bool makeEntityWaypointMarker(const ActorBounds& bounds,
                                     std::array<BoxSegment, 5>& segments) {
    if (!validActorBounds(bounds)) return false;

    constexpr float radius = 0.18f;
    constexpr float markerY = 0.06f;
    constexpr float stemHeight = 0.36f;
    const float centerX = (bounds.min.x + bounds.max.x) * 0.5f;
    const float centerZ = (bounds.min.z + bounds.max.z) * 0.5f;
    const float y = bounds.min.y + markerY;

    const BoxVec3 north{centerX, y, centerZ - radius};
    const BoxVec3 east{centerX + radius, y, centerZ};
    const BoxVec3 south{centerX, y, centerZ + radius};
    const BoxVec3 west{centerX - radius, y, centerZ};
    const BoxVec3 stemTop{centerX, y + stemHeight, centerZ};

    segments = {{
        {north, east},
        {east, south},
        {south, west},
        {west, north},
        {{centerX, y, centerZ}, stemTop}
    }};
    return true;
}

} // namespace player_beam
