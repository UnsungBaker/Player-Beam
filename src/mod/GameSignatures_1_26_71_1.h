#pragma once

#include <string_view>

namespace player_beam::game_signatures::bedrock_1_26_71_1 {

// Exact-build fingerprints transcribed from the public 1.26.71.1 profile.
// These identify byte sequences only; they do not establish C++ prototypes,
// object layouts, actor enumeration semantics, or safe detour boundaries.
inline constexpr std::string_view NormalTick =
    "E8 0F 19 FC FD 7B 01 A9 FC 6F 02 A9 FA 67 03 A9 F8 5F 04 A9 F6 57 05 A9 F4 4F 06 A9 FD 43 00 91 FF C3 09 D1 54 D0 3B D5 F3 03 00 AA 88 16 40 F9";
inline constexpr std::string_view RenderLevel =
    "FF 83 07 D1 EE AB 00 FD ED B3 15 6D EB AB 16 6D E9 A3 17 6D FD FB 18 A9 FC CF 00 F9 FA 67 1A A9 F8 5F 1B A9 F6 57 1C A9 F4 4F 1D A9 FD 23 06 91 57 D0 3B D5 F3 03 00 AA F4 03 02 AA E8 16 40 F9";
inline constexpr std::string_view TessellatorBegin =
    "FD 7B BC A9 F8 5F 01 A9 F6 57 02 A9 F4 4F 03 A9 FD 03 00 91 08 60 4A 39 09 54 49 39 08 01 09 2A 28 0E 00 35 F3 03 00 AA 1F 90 02 B9 F6 03 04 2A";
inline constexpr std::string_view TessellatorColor =
    "E8 6F A8 52 0C 50 49 39 04 01 27 1E 00 08 24 1E 21 08 24 1E 42 08 24 1E 63 08 24 1E 08 00 38 1E 29 00 38 1E 4A 00 38 1E 6B 00 38 1E EC 02 00 37";
inline constexpr std::string_view TessellatorVertex =
    "FF C3 02 D1 EA 1B 00 FD E9 23 04 6D FD 7B 05 A9 FC 6F 06 A9 FA 67 07 A9 F8 5F 08 A9 F6 57 09 A9 F4 4F 0A A9 FD 43 01 91 5B D0 3B D5 68 17 40 F9";
inline constexpr std::string_view MeshHelpersRenderMeshImmediately2 =
    "FD 7B BC A9 FC 5F 01 A9 F6 57 02 A9 F4 4F 03 A9 FD 03 00 91 FF C3 09 D1 57 D0 3B D5 F6 03 00 AA E0 03 01 AA E8 16 40 F9 F4 03 03 AA F5 03 02 AA";
// Historical byte-pattern candidate only. Exact-target disassembly placed this
// match at 0x0902bccc inside an existing caller, immediately after an indirect
// call; it is NOT a function entry and must never be bound or called as one.
inline constexpr std::string_view MaterialGroupCommon =
    "80 8C 05 F0 00 20 33 91 A1 83 00 D1 A2 43 01 D1 E4 83 01 91 E3 03 14 AA 25 00 80 52 1E D2 46 94 F4 37 40 F9 FF 7F 06 A9 F4 06 00 B4 81 22 00 91";

} // namespace player_beam::game_signatures::bedrock_1_26_71_1
