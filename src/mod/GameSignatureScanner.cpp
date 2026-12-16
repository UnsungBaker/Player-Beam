#include "mod/GameSignatureScanner.h"

#include <link.h>

#include <cstdint>
#include <cstring>
#include <limits>
#include <span>
#include <string>
#include <string_view>

namespace player_beam {
namespace {

constexpr std::string_view kGameLibraryName = "libminecraftpe.so";

struct ScanRequest {
    std::string_view libraryName;
    const CompiledSignature* signature;
    SignatureMatch result{SignatureMatch::Missing};
    std::uintptr_t address{};
};

struct BuildIdRequest {
    std::string_view libraryName;
    std::string* buildId;
    bool found{};
};

bool readBuildId(const dl_phdr_info* info, std::string& buildId) {
    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const auto& header = info->dlpi_phdr[i];
        if (header.p_type != PT_NOTE || header.p_memsz < sizeof(ElfW(Nhdr)) ||
            header.p_memsz > std::numeric_limits<std::size_t>::max()) continue;

        const auto base = static_cast<std::uintptr_t>(info->dlpi_addr);
        if (header.p_vaddr > std::numeric_limits<std::uintptr_t>::max() - base) continue;
        const auto start = base + static_cast<std::uintptr_t>(header.p_vaddr);
        const auto size = static_cast<std::size_t>(header.p_memsz);
        if (size > std::numeric_limits<std::uintptr_t>::max() - start) continue;

        const auto* bytes = reinterpret_cast<const std::uint8_t*>(start);
        std::size_t offset = 0;
        while (offset <= size && size - offset >= sizeof(ElfW(Nhdr))) {
            ElfW(Nhdr) note{};
            std::memcpy(&note, bytes + offset, sizeof(note));
            offset += sizeof(note);

            const auto align4 = [](std::size_t value) {
                return (value + 3U) & ~std::size_t{3U};
            };
            const auto nameSize = static_cast<std::size_t>(note.n_namesz);
            const auto descSize = static_cast<std::size_t>(note.n_descsz);
            const auto alignedName = align4(nameSize);
            const auto alignedDesc = align4(descSize);
            if (alignedName < nameSize || alignedDesc < descSize ||
                alignedName > size - offset) break;

            const auto* name = bytes + offset;
            offset += alignedName;
            if (alignedDesc > size - offset) break;
            const auto* desc = bytes + offset;
            offset += alignedDesc;

            if (note.n_type != 3 || nameSize != 4 ||
                std::memcmp(name, "GNU", 4) != 0 || descSize == 0) continue;

            constexpr char hex[] = "0123456789abcdef";
            buildId.clear();
            buildId.reserve(descSize * 2);
            for (std::size_t j = 0; j < descSize; ++j) {
                buildId.push_back(hex[desc[j] >> 4]);
                buildId.push_back(hex[desc[j] & 0x0F]);
            }
            return true;
        }
    }
    return false;
}

int scanModule(dl_phdr_info* info, std::size_t, void* opaque) {
    auto& request = *static_cast<ScanRequest*>(opaque);
    if (!info->dlpi_name) return 0;

    const std::string_view path{info->dlpi_name};
    const auto slash = path.find_last_of('/');
    const auto basename = slash == std::string_view::npos ? path : path.substr(slash + 1);
    if (basename != request.libraryName) return 0;

    for (ElfW(Half) i = 0; i < info->dlpi_phnum; ++i) {
        const auto& header = info->dlpi_phdr[i];
        if (header.p_type != PT_LOAD || (header.p_flags & (PF_R | PF_X)) != (PF_R | PF_X) ||
            header.p_filesz == 0 || header.p_filesz > std::numeric_limits<std::size_t>::max()) continue;

        const auto base = static_cast<std::uintptr_t>(info->dlpi_addr);
        if (header.p_vaddr > std::numeric_limits<std::uintptr_t>::max() - base) continue;
        const auto start = base + static_cast<std::uintptr_t>(header.p_vaddr);
        const auto size = static_cast<std::size_t>(header.p_filesz);
        if (size > std::numeric_limits<std::uintptr_t>::max() - start) continue;

        const auto bytes = std::span<const std::uint8_t>{
            reinterpret_cast<const std::uint8_t*>(start), size};
        std::size_t offset = 0;
        const auto match = findUniqueSignatureAligned(bytes, *request.signature, start, 4, offset);
        if (match == SignatureMatch::Ambiguous) {
            request.result = SignatureMatch::Ambiguous;
            request.address = 0;
            return 1;
        }
        if (match == SignatureMatch::Unique) {
            if (request.result == SignatureMatch::Unique) {
                request.result = SignatureMatch::Ambiguous;
                request.address = 0;
                return 1;
            }
            request.result = SignatureMatch::Unique;
            request.address = start + offset;
        }
    }
    return 1;
}

int findBuildIdModule(dl_phdr_info* info, std::size_t, void* opaque) {
    auto& request = *static_cast<BuildIdRequest*>(opaque);
    if (!info->dlpi_name) return 0;

    const std::string_view path{info->dlpi_name};
    const auto slash = path.find_last_of('/');
    const auto basename = slash == std::string_view::npos ? path : path.substr(slash + 1);
    if (basename != request.libraryName) return 0;

    request.found = readBuildId(info, *request.buildId);
    return 1;
}

} // namespace

SignatureMatch findGameSignature(std::string_view pattern, std::uintptr_t& address) {
    address = 0;
    const auto signature = compileSignature(pattern);
    if (!signature.valid) return SignatureMatch::Missing;

    ScanRequest request{kGameLibraryName, &signature};
    dl_iterate_phdr(scanModule, &request);
    address = request.result == SignatureMatch::Unique ? request.address : 0;
    return request.result;
}

bool getLoadedGameBuildId(std::string& buildId) {
    buildId.clear();
    BuildIdRequest request{kGameLibraryName, &buildId};
    dl_iterate_phdr(findBuildIdModule, &request);
    return request.found;
}

} // namespace player_beam
