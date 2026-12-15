#include "mod/GameSignatureScanner.h"

#include <link.h>

#include <limits>
#include <string_view>

namespace player_beam {
namespace {

struct ScanRequest {
    std::string_view libraryName;
    const CompiledSignature* signature;
    SignatureMatch result{SignatureMatch::Missing};
    std::uintptr_t address{};
};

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
            header.p_filesz == 0 || header.p_filesz > std::numeric_limits<std::size_t>::max()) {
            continue;
        }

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

} // namespace

SignatureMatch findGameSignature(std::string_view pattern, std::uintptr_t& address) {
    address = 0;
    const auto signature = compileSignature(pattern);
    if (!signature.valid) return SignatureMatch::Missing;

    ScanRequest request{"libminecraftpe.so", &signature};
    dl_iterate_phdr(scanModule, &request);
    address = request.result == SignatureMatch::Unique ? request.address : 0;
    return request.result;
}

} // namespace player_beam
