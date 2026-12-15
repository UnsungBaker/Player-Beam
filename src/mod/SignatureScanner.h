#pragma once

#include <cstddef>
#include <cstdint>
#include <charconv>
#include <span>
#include <string_view>
#include <vector>

namespace player_beam {

struct SignatureByte {
    std::uint8_t value{};
    bool fixed{};
};

struct CompiledSignature {
    std::vector<SignatureByte> bytes;
    bool valid{};
};

enum class SignatureMatch {
    Missing,
    Unique,
    Ambiguous
};

inline CompiledSignature compileSignature(std::string_view text) {
    CompiledSignature result;
    while (!text.empty()) {
        const auto end = text.find(' ');
        const auto token = text.substr(0, end);
        if (token.empty()) return {};
        if (token == "?") {
            result.bytes.push_back({0, false});
        } else {
            unsigned value = 0;
            const auto parsed = std::from_chars(token.data(), token.data() + token.size(), value, 16);
            if (parsed.ec != std::errc{} || parsed.ptr != token.data() + token.size() || value > 0xff)
                return {};
            result.bytes.push_back({static_cast<std::uint8_t>(value), true});
        }
        if (end == std::string_view::npos) break;
        text.remove_prefix(end + 1);
    }
    result.valid = !result.bytes.empty();
    return result;
}

inline bool signatureMatches(std::span<const std::uint8_t> memory,
                             std::size_t offset,
                             const CompiledSignature& signature) {
    if (!signature.valid || offset > memory.size() ||
        signature.bytes.size() > memory.size() - offset) return false;
    for (std::size_t i = 0; i < signature.bytes.size(); ++i) {
        const auto& byte = signature.bytes[i];
        if (byte.fixed && memory[offset + i] != byte.value) return false;
    }
    return true;
}

inline SignatureMatch findUniqueSignature(std::span<const std::uint8_t> memory,
                                          const CompiledSignature& signature,
                                          std::size_t& matchOffset) {
    matchOffset = 0;
    if (!signature.valid || signature.bytes.size() > memory.size()) return SignatureMatch::Missing;
    bool found = false;
    const auto last = memory.size() - signature.bytes.size();
    for (std::size_t offset = 0; offset <= last; ++offset) {
        if (!signatureMatches(memory, offset, signature)) continue;
        if (found) {
            matchOffset = 0;
            return SignatureMatch::Ambiguous;
        }
        found = true;
        matchOffset = offset;
    }
    return found ? SignatureMatch::Unique : SignatureMatch::Missing;
}

inline SignatureMatch findUniqueSignatureAligned(std::span<const std::uint8_t> memory,
                                                 const CompiledSignature& signature,
                                                 std::uintptr_t baseAddress,
                                                 std::size_t alignment,
                                                 std::size_t& matchOffset) {
    matchOffset = 0;
    if (!alignment || !signature.valid || signature.bytes.size() > memory.size())
        return SignatureMatch::Missing;
    const auto remainder = static_cast<std::size_t>(baseAddress % alignment);
    const auto first = remainder == 0 ? 0 : alignment - remainder;
    if (first > memory.size() || signature.bytes.size() > memory.size() - first)
        return SignatureMatch::Missing;
    bool found = false;
    const auto last = memory.size() - signature.bytes.size();
    for (std::size_t offset = first; offset <= last;) {
        if (signatureMatches(memory, offset, signature)) {
            if (found) {
                matchOffset = 0;
                return SignatureMatch::Ambiguous;
            }
            found = true;
            matchOffset = offset;
        }
        if (alignment > last - offset) break;
        offset += alignment;
    }
    return found ? SignatureMatch::Unique : SignatureMatch::Missing;
}

} // namespace player_beam
