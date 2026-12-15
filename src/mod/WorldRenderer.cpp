#include "mod/WorldRenderer.h"

#include "mod/GameSignatureScanner.h"
#include "mod/GameSignatures.h"
#include "mod/PlayerBoxGeometry.h"

#include <pl/memory/Hook.hpp>

#include <array>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <dlfcn.h>
#include <mutex>
#include <string_view>

namespace player_beam {
namespace {

using RenderFn = void (*)(void*, void*, void*);
using TickFn = void (*)(void*);
using TessellatorBeginFn = void (*)(void*, void*, int, int, int);
using TessellatorColorFn = void (*)(void*, float, float, float, float);
using TessellatorVertexFn = void (*)(void*, float, float, float);
using RenderMeshFn = void (*)(void*, void*, void*, char*);
using ActorIsPlayerFn = bool (*)(void*);

struct Vec3 {
    float x;
    float y;
    float z;
};

struct NativeActorEntry {
    void* actor;
    float distanceSquared;
};

struct NativeActorVector {
    NativeActorEntry* begin;
    NativeActorEntry* end;
    NativeActorEntry* capacityEnd;
};

using FetchNearbyFn = NativeActorVector (*)(void*, const Vec3&, int);
using ReleaseBufferFn = void (*)(void*);

struct ActorAabb {
    Vec3 min;
    Vec3 max;
};

struct PlayerSnapshot {
    void* actor{};
    Vec3 position{};
};

constexpr std::uintptr_t kStateVectorComponent = 0x230;
constexpr std::uintptr_t kAabbComponentSlot = 0x230 + 0x8;
constexpr std::uintptr_t kLevelRendererPlayer = 0x440;
constexpr std::uintptr_t kCameraPosition = 0x61C;
constexpr std::uintptr_t kSelectionBoxMaterial = 0x1090;
constexpr std::uintptr_t kScreenTessellator = 0xB0;
constexpr std::uintptr_t kScreenColorHolder = 0x30;
constexpr std::uintptr_t kShaderColorDirty = 0x10;
constexpr std::size_t kMeshDataSize = 0x58;
constexpr int kMobActorType = 0x100;
constexpr float kNearbyExtent = 30.0f;

std::atomic<bool> g_enabled{false};
std::mutex g_snapshotMutex;
PlayerSnapshot g_player{};
ModConfig g_config{};

RenderFn g_renderOriginal{};
TickFn g_tickOriginal{};
TessellatorBeginFn g_tessBegin{};
TessellatorColorFn g_tessColor{};
TessellatorVertexFn g_tessVertex{};
RenderMeshFn g_renderMesh{};
ActorIsPlayerFn g_actorIsPlayer{};
FetchNearbyFn g_fetchNearby{};
ReleaseBufferFn g_releaseBuffer{};

bool readPointer(std::uintptr_t address, std::uintptr_t& value) {
    if (address < 0x1000) return false;
    std::memcpy(&value, reinterpret_cast<const void*>(address), sizeof(value));
    return value >= 0x1000;
}

bool readActorAabb(void* actor, ActorBounds& bounds) {
    if (!actor) return false;

    const auto actorAddress = reinterpret_cast<std::uintptr_t>(actor);
    std::uintptr_t componentBase{};
    std::uintptr_t aabbComponent{};
    if (!readPointer(actorAddress + kStateVectorComponent, componentBase) ||
        !readPointer(actorAddress + kAabbComponentSlot, aabbComponent)) {
        return false;
    }

    ActorAabb nativeBounds{};
    std::memcpy(&nativeBounds, reinterpret_cast<const void*>(aabbComponent),
                sizeof(nativeBounds));

    bounds = {{nativeBounds.min.x, nativeBounds.min.y, nativeBounds.min.z},
              {nativeBounds.max.x, nativeBounds.max.y, nativeBounds.max.z}};
    return std::isfinite(bounds.min.x) && std::isfinite(bounds.min.y) &&
           std::isfinite(bounds.min.z) && std::isfinite(bounds.max.x) &&
           std::isfinite(bounds.max.y) && std::isfinite(bounds.max.z) &&
           bounds.max.y > bounds.min.y && bounds.max.x > bounds.min.x &&
           bounds.max.z > bounds.min.z;
}

class ScopedShaderColor {
public:
    explicit ScopedShaderColor(void* screenContext) {
        if (!screenContext) return;
        const auto address = reinterpret_cast<std::uintptr_t>(screenContext) +
                             kScreenColorHolder;
        std::uintptr_t holder{};
        if (!readPointer(address, holder)) return;
        mHolder = reinterpret_cast<std::byte*>(holder);
        std::memcpy(mSaved.data(), mHolder, sizeof(mSaved));
        constexpr std::array<float, 4> white{1.0f, 1.0f, 1.0f, 1.0f};
        std::memcpy(mHolder, white.data(), sizeof(white));
        markDirty();
    }

    ~ScopedShaderColor() {
        if (!mHolder) return;
        std::memcpy(mHolder, mSaved.data(), sizeof(mSaved));
        markDirty();
    }

    explicit operator bool() const noexcept { return mHolder != nullptr; }
    ScopedShaderColor(const ScopedShaderColor&) = delete;
    ScopedShaderColor& operator=(const ScopedShaderColor&) = delete;

private:
    void markDirty() {
        mHolder[kShaderColorDirty] = std::byte{1};
    }

    std::byte* mHolder{};
    std::array<float, 4> mSaved{};
};

bool parseColor(std::string_view hex, float& red, float& green, float& blue) {
    if (hex.size() != 7 || hex.front() != '#') return false;
    unsigned value = 0;
    for (std::size_t i = 1; i < hex.size(); ++i) {
        const char c = hex[i];
        unsigned digit = 0;
        if (c >= '0' && c <= '9') digit = static_cast<unsigned>(c - '0');
        else if (c >= 'a' && c <= 'f') digit = static_cast<unsigned>(c - 'a' + 10);
        else if (c >= 'A' && c <= 'F') digit = static_cast<unsigned>(c - 'A' + 10);
        else return false;
        value = (value << 4) | digit;
    }
    red = static_cast<float>((value >> 16) & 0xFF) / 255.0f;
    green = static_cast<float>((value >> 8) & 0xFF) / 255.0f;
    blue = static_cast<float>(value & 0xFF) / 255.0f;
    return true;
}

void drawPlayerBoxes(void* levelRenderer, void* screenContext) {
    if (!g_enabled.load(std::memory_order_acquire) || !screenContext ||
        !g_tessBegin || !g_tessColor || !g_tessVertex || !g_renderMesh ||
        !g_actorIsPlayer || !g_fetchNearby || !g_releaseBuffer) {
        return;
    }

    PlayerSnapshot local{};
    {
        const std::lock_guard lock(g_snapshotMutex);
        local = g_player;
    }
    if (!local.actor || !levelRenderer) return;

    std::uintptr_t tessellatorAddress{};
    if (!readPointer(reinterpret_cast<std::uintptr_t>(screenContext) +
                         kScreenTessellator,
                     tessellatorAddress)) {
        return;
    }

    std::uintptr_t rendererPlayer{};
    if (!readPointer(reinterpret_cast<std::uintptr_t>(levelRenderer) +
                         kLevelRendererPlayer,
                     rendererPlayer)) {
        return;
    }

    Vec3 camera{};
    std::memcpy(&camera,
                reinterpret_cast<const void*>(rendererPlayer + kCameraPosition),
                sizeof(camera));
    if (!std::isfinite(camera.x) || !std::isfinite(camera.y) ||
        !std::isfinite(camera.z)) {
        return;
    }

    const auto materialAddress = rendererPlayer + kSelectionBoxMaterial;
    std::uintptr_t materialValue{};
    if (!readPointer(materialAddress, materialValue)) return;
    void* material = reinterpret_cast<void*>(materialAddress);

    ScopedShaderColor shaderColor(screenContext);
    if (!shaderColor) return;

    float red{}, green{}, blue{};
    if (!parseColor(g_config.boxColor, red, green, blue)) return;

    const Vec3 extent{kNearbyExtent, kNearbyExtent, kNearbyExtent};
    NativeActorVector actors =
        g_fetchNearby(local.actor, extent, kMobActorType);

    struct BufferGuard {
        NativeActorVector& value;
        ReleaseBufferFn release;
        ~BufferGuard() {
            if (value.begin && release) release(value.begin);
        }
    } bufferGuard{actors, g_releaseBuffer};

    if (!actors.begin || !actors.end || actors.end < actors.begin) return;
    const auto count = static_cast<std::size_t>(actors.end - actors.begin);
    if (count > 1024) return;

    void* tessellator = reinterpret_cast<void*>(tessellatorAddress);
    alignas(8) char meshData[kMeshDataSize]{};
    std::array<BoxSegment, 12> edges{};

    for (auto* entry = actors.begin; entry != actors.end; ++entry) {
        void* actor = entry->actor;
        if (!actor || actor == local.actor || !g_actorIsPlayer(actor)) continue;

        ActorBounds bounds{};
        if (!readActorAabb(actor, bounds) ||
            !makePlayerBoxEdges(bounds, g_config.boxWidth, edges)) {
            continue;
        }

        g_tessBegin(tessellator, nullptr, 4,
                    static_cast<int>(edges.size() * 2), 0);
        g_tessColor(tessellator, red, green, blue, 1.0f);
        for (const auto& edge : edges) {
            g_tessVertex(tessellator, edge.from.x - camera.x,
                         edge.from.y - camera.y, edge.from.z - camera.z);
            g_tessVertex(tessellator, edge.to.x - camera.x,
                         edge.to.y - camera.y, edge.to.z - camera.z);
        }
        g_renderMesh(screenContext, tessellator, material, meshData);
    }
}

void tickDetour(void* actor) {
    if (g_tickOriginal) g_tickOriginal(actor);
    if (!g_enabled.load(std::memory_order_acquire) || !actor) return;

    std::uintptr_t stateVector{};
    if (!readPointer(reinterpret_cast<std::uintptr_t>(actor) +
                         kStateVectorComponent,
                     stateVector)) {
        return;
    }

    Vec3 position{};
    std::memcpy(&position, reinterpret_cast<const void*>(stateVector),
                sizeof(position));
    if (!std::isfinite(position.x) || !std::isfinite(position.y) ||
        !std::isfinite(position.z)) {
        return;
    }

    const std::lock_guard lock(g_snapshotMutex);
    g_player = {actor, position};
}

void renderDetour(void* levelRenderer, void* screenContext, void* view) {
    if (g_renderOriginal) g_renderOriginal(levelRenderer, screenContext, view);
    drawPlayerBoxes(levelRenderer, screenContext);
}

bool resolve(std::string_view pattern, std::uintptr_t& address) {
    return findGameSignature(pattern, address) == SignatureMatch::Unique &&
           address != 0;
}

} // namespace

bool startWorldRenderer(const ModConfig& config) {
    if (g_enabled.load(std::memory_order_acquire)) return true;

    std::array<std::uintptr_t, 8> addresses{};
    const std::array<std::string_view, 8> patterns{
        game_signatures::RenderLevel,
        game_signatures::NormalTick,
        game_signatures::TessellatorBegin,
        game_signatures::TessellatorColor,
        game_signatures::TessellatorVertex,
        game_signatures::MeshHelpersRenderMeshImmediately2,
        game_signatures::ActorIsPlayer,
        game_signatures::ActorFetchNearbyActorsSorted,
    };

    for (std::size_t i = 0; i < patterns.size(); ++i) {
        if (!resolve(patterns[i], addresses[i])) return false;
    }

    void* gameLibrary = dlopen("libminecraftpe.so", RTLD_NOW | RTLD_NOLOAD);
    if (!gameLibrary) return false;
    auto releaseBuffer =
        reinterpret_cast<ReleaseBufferFn>(dlsym(gameLibrary, "_ZdlPv"));
    dlclose(gameLibrary);
    if (!releaseBuffer) return false;

    g_tessBegin = reinterpret_cast<TessellatorBeginFn>(addresses[2]);
    g_tessColor = reinterpret_cast<TessellatorColorFn>(addresses[3]);
    g_tessVertex = reinterpret_cast<TessellatorVertexFn>(addresses[4]);
    g_renderMesh = reinterpret_cast<RenderMeshFn>(addresses[5]);
    g_actorIsPlayer = reinterpret_cast<ActorIsPlayerFn>(addresses[6]);
    g_fetchNearby = reinterpret_cast<FetchNearbyFn>(addresses[7]);
    g_releaseBuffer = releaseBuffer;
    g_config = config;

    if (pl::memory::hook(reinterpret_cast<void*>(addresses[1]),
                         reinterpret_cast<void*>(tickDetour),
                         reinterpret_cast<void**>(&g_tickOriginal)) != 0) {
        g_tessBegin = nullptr;
        g_tessColor = nullptr;
        g_tessVertex = nullptr;
        g_renderMesh = nullptr;
        g_actorIsPlayer = nullptr;
        g_fetchNearby = nullptr;
        g_releaseBuffer = nullptr;
        return false;
    }

    if (pl::memory::hook(reinterpret_cast<void*>(addresses[0]),
                         reinterpret_cast<void*>(renderDetour),
                         reinterpret_cast<void**>(&g_renderOriginal)) != 0) {
        pl::memory::unhook(reinterpret_cast<void*>(addresses[1]),
                           reinterpret_cast<void*>(tickDetour));
        g_tickOriginal = nullptr;
        g_tessBegin = nullptr;
        g_tessColor = nullptr;
        g_tessVertex = nullptr;
        g_renderMesh = nullptr;
        g_actorIsPlayer = nullptr;
        g_fetchNearby = nullptr;
        g_releaseBuffer = nullptr;
        return false;
    }

    g_enabled.store(true, std::memory_order_release);
    return true;
}

void stopWorldRenderer() {
    if (!g_enabled.exchange(false, std::memory_order_acq_rel)) return;

    std::array<std::uintptr_t, 8> addresses{};
    const std::array<std::string_view, 8> patterns{
        game_signatures::RenderLevel,
        game_signatures::NormalTick,
        game_signatures::TessellatorBegin,
        game_signatures::TessellatorColor,
        game_signatures::TessellatorVertex,
        game_signatures::MeshHelpersRenderMeshImmediately2,
        game_signatures::ActorIsPlayer,
        game_signatures::ActorFetchNearbyActorsSorted,
    };
    for (std::size_t i = 0; i < patterns.size(); ++i) {
        resolve(patterns[i], addresses[i]);
    }

    if (addresses[0]) {
        pl::memory::unhook(reinterpret_cast<void*>(addresses[0]),
                           reinterpret_cast<void*>(renderDetour));
    }
    if (addresses[1]) {
        pl::memory::unhook(reinterpret_cast<void*>(addresses[1]),
                           reinterpret_cast<void*>(tickDetour));
    }

    g_renderOriginal = nullptr;
    g_tickOriginal = nullptr;
    g_tessBegin = nullptr;
    g_tessColor = nullptr;
    g_tessVertex = nullptr;
    g_renderMesh = nullptr;
    g_actorIsPlayer = nullptr;
    g_fetchNearby = nullptr;
    g_releaseBuffer = nullptr;
    {
        const std::lock_guard lock(g_snapshotMutex);
        g_player = {};
    }
}

} // namespace player_beam
