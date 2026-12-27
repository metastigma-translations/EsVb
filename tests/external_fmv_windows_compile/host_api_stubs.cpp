#include "cpu_state.h"
#include "func_override.h"
#include "gpu_fmv_hd.h"
#include "mod_plugins.h"
#include "mdec.h"
#include "psx_memory.h"

#include <cstdint>
#include <cstdio>
#include <cstring>
#include <unordered_map>
#include <vector>

namespace {

struct SourceTag {
    int32_t lba = -1;
    uint64_t generation = 0;
};

struct Registration {
    PSXModFunctionOverrideFn callback = nullptr;
    uint32_t address = 0;
    uint32_t guard[4]{};
    int guard_words = 0;
    int32_t credit = 0;
    char id[64]{};
};

struct TestState {
    std::vector<uint8_t> ram;
    std::unordered_map<uint32_t, SourceTag> tags;
    std::vector<uint32_t> marked_addresses;
    Registration registration;
    uint32_t take_calls = 0;
    uint32_t original_calls = 0;
    uint32_t dma_count_halfword = 0x2C60u;
    uint32_t command_prefix = 0x38000000u;
    bool capture_enabled = true;

    TestState() : ram(PSX_MAIN_RAM_RETAIL_BYTES, 0) {}
};

TestState &state() {
    static TestState value;
    return value;
}

uint32_t ram_offset(uint32_t address) {
    return psx_ram_canonical_offset(address);
}

void ram_write_word(uint32_t address, uint32_t value) {
    const uint32_t offset = ram_offset(address);
    if (offset > state().ram.size() - sizeof(value)) return;
    std::memcpy(state().ram.data() + offset, &value, sizeof(value));
}

void seed_sector(uint32_t source, int32_t lba, uint64_t generation,
                 int missing_word = -1, int mixed_word = -1) {
    state().tags.clear();
    state().marked_addresses.clear();
    state().take_calls = 0;
    state().original_calls = 0;
    for (uint32_t word = 0; word < 504u; ++word) {
        if (static_cast<int>(word) == missing_word) continue;
        const int32_t tag_lba = static_cast<int>(word) == mixed_word ? lba + 1 : lba;
        state().tags.emplace(ram_offset(source + word * 4u),
                             SourceTag{tag_lba, generation});
    }
}

bool check(bool condition, const char *name) {
    if (!condition) std::fprintf(stderr, "FAIL VLC provenance hook: %s\n", name);
    return condition;
}

bool run_valid_sector(uint32_t destination, uint32_t dma_count_halfword,
                      uint32_t expected_words) {
    constexpr uint32_t source = 0x80100000u;
    constexpr int32_t expected_lba = 55409;
    constexpr uint64_t expected_generation = 0x123456789ABCull;
    seed_sector(source, expected_lba, expected_generation);
    state().dma_count_halfword = dma_count_halfword;
    state().command_prefix = 0x38000000u;

    CPUState cpu{};
    cpu.gpr[4] = source;
    cpu.gpr[5] = destination;
    const auto callback = state().registration.callback;
    const int handled = callback ? callback(&cpu) : 0;

    bool ok = true;
    ok &= check(handled == 1, "valid source handled");
    ok &= check(state().original_calls == 1u, "original VLC function called exactly once");
    ok &= check(state().take_calls == 504u, "all 504 source-sector tags consumed");
    bool source_tags_remain = false;
    for (uint32_t word = 0; word < 504u; ++word)
        source_tags_remain |= state().tags.find(ram_offset(source + word * 4u)) !=
                              state().tags.end();
    ok &= check(!source_tags_remain, "source STRRBUF tags fully consumed");
    const uint32_t derived_words = (state().dma_count_halfword >> 5u) * 32u;
    const uint32_t expected_command = 0x38000000u | state().dma_count_halfword;
    ok &= check(psx_mod_read_word(destination) == expected_command,
                "fixture emits generated MDEC DECODE command");
    ok &= check((expected_command >> 29u) == 1u,
                "generated command has MDEC DECODE opcode");
    ok &= check(derived_words == expected_words,
                "MDEC command derives exact DMA0 word count");
    ok &= check(state().marked_addresses.size() == derived_words,
                "only MDEC-command/BCR-derived DMA0 payload words marked");

    for (uint32_t word = 0; word < derived_words; ++word) {
        const uint32_t expected = destination + 4u + word * 4u;
        ok &= check(state().marked_addresses[word] == expected,
                    "marked range is contiguous from VLCBUF + 4");
        const auto it = state().tags.find(ram_offset(expected));
        ok &= check(it != state().tags.end() &&
                    it->second.lba == expected_lba &&
                    it->second.generation == expected_generation,
                    "marked VLCBUF word retains exact LBA/generation");
    }
    ok &= check(state().tags.find(ram_offset(destination)) == state().tags.end(),
                "MDEC command word is not marked");
    ok &= check(state().tags.find(ram_offset(destination + 4u + derived_words * 4u)) ==
                    state().tags.end(),
                "words beyond DMA0 BCR are not marked");
    return ok;
}

bool run_rejected_sector(int missing_word, int mixed_word,
                         uint32_t dma_count_halfword, bool capture_enabled,
                         uint64_t generation = 0x123456789ABCull,
                         uint32_t command_prefix = 0x38000000u) {
    constexpr uint32_t source = 0x80100000u;
    constexpr uint32_t destination = 0x80110000u;
    seed_sector(source, 55409, generation, missing_word, mixed_word);
    state().dma_count_halfword = dma_count_halfword;
    state().command_prefix = command_prefix;
    state().capture_enabled = capture_enabled;

    CPUState cpu{};
    cpu.gpr[4] = source;
    cpu.gpr[5] = destination;
    const auto callback = state().registration.callback;
    const int handled = callback ? callback(&cpu) : 0;

    bool ok = true;
    ok &= check(handled == 1, "rejected provenance still falls back to original");
    ok &= check(state().original_calls == 1u, "original runs exactly once on rejected tag set");
    if (capture_enabled) {
        ok &= check(state().take_calls == 504u, "all raw tags consumed on fail-closed path");
        ok &= check(state().tags.empty(), "raw tags do not hold failed generation open");
    } else {
        ok &= check(state().take_calls == 0u, "capture-disabled path does not consume tags");
    }
    ok &= check(state().marked_addresses.empty(), "rejected input never manufactures output tags");
    return ok;
}

} // namespace

extern "C" uint32_t mdec_get_color_decode_count(void) { return 0u; }
extern "C" uint32_t mdec_get_decode_count(void) { return 0u; }
extern "C" void mdec_debug_get_state(MDECDebugState *out) {
    if (out) std::memset(out, 0, sizeof(*out));
}
extern "C" int mdec_get_last_color_decode_source(MDECDecodeSourceRange *out) {
    if (out) {
        *out = {};
        out->first_lba = -1;
        out->last_lba = -1;
    }
    return 0;
}

extern "C" int gpu_fmv_hd_set_external_provider(const FmvHdExternalProvider *) { return 1; }
extern "C" void gpu_fmv_hd_set_external_provider_enabled(int) {}
extern "C" void gpu_fmv_hd_preload(void) {}
extern "C" int gpu_fmv_hd_decode_external_audio_sector(
    int, uint8_t, uint8_t, uint8_t, int16_t *, uint32_t) { return 0; }

extern "C" int psx_fmv_provenance_capture_set_enabled(int enabled) {
    state().capture_enabled = enabled != 0;
    return 1;
}
extern "C" int psx_fmv_provenance_capture_enabled(void) {
    return state().capture_enabled ? 1 : 0;
}
extern "C" int psx_fmv_provenance_take_word(
    uint32_t address, int32_t *lba, uint64_t *generation) {
    ++state().take_calls;
    const uint32_t offset = ram_offset(address);
    const auto it = state().tags.find(offset);
    if (it == state().tags.end()) return 0;
    if (lba) *lba = it->second.lba;
    if (generation) *generation = it->second.generation;
    state().tags.erase(it);
    return 1;
}
extern "C" void psx_fmv_provenance_mark_cdrom_word(
    uint32_t address, int32_t lba, uint64_t generation) {
    state().marked_addresses.push_back(address);
    state().tags[ram_offset(address)] = SourceTag{lba, generation};
}
extern "C" uint32_t psx_fmv_provenance_count_words(uint64_t generation) {
    if (generation == 0u) return 0u;
    uint32_t count = 0u;
    for (const auto &entry : state().tags) {
        if (entry.second.generation == generation) ++count;
    }
    return count;
}
extern "C" uint32_t psx_mod_read_word(uint32_t address) {
    const uint32_t offset = ram_offset(address);
    uint32_t value = 0;
    if (offset <= state().ram.size() - sizeof(value))
        std::memcpy(&value, state().ram.data() + offset, sizeof(value));
    return value;
}
extern "C" void func_override_call_original(CPUState *cpu) {
    ++state().original_calls;
    if (!cpu) return;
    ram_write_word(cpu->gpr[5], state().command_prefix |
                   (state().dma_count_halfword & 0xFFFFu));
}
extern "C" int psx_mod_register_function_override(
    const char *id, uint32_t address, PSXModFunctionOverrideFn callback,
    const uint32_t *guard, int guard_words, int32_t credit) {
    Registration &registration = state().registration;
    registration.callback = callback;
    registration.address = address;
    registration.guard_words = guard_words;
    registration.credit = credit;
    if (id) std::snprintf(registration.id, sizeof(registration.id), "%s", id);
    if (guard && guard_words > 0 && guard_words <= 4)
        std::memcpy(registration.guard, guard,
                    static_cast<size_t>(guard_words) * sizeof(uint32_t));
    return 1;
}

extern "C" {
uint32_t g_psx_ram_size = PSX_MAIN_RAM_RETAIL_BYTES;
uint32_t g_psx_ram_mask = PSX_MAIN_RAM_RETAIL_BYTES - 1u;
}

extern "C" int gpu_fmv_hd_get_stella_stream_info(
    int32_t, FmvHdIndexHeader *header, uint32_t *audio_sector_count) {
    if (header) *header = {};
    if (audio_sector_count) *audio_sector_count = 0;
    return 0;
}

extern "C" int psx_mod_register_activation_plugin(
    const char *, PSXModActivationCallback) { return 1; }
extern "C" int psx_mod_register_session_reset_plugin(
    const char *, PSXModActivationCallback) { return 1; }

int main() {
    bool ok = true;
    const Registration &registration = state().registration;
    static constexpr uint32_t expected_guard[4] = {
        0x3C088007u, 0x250809E8u, 0x3C068007u, 0x24C61218u
    };
    ok &= check(registration.callback != nullptr, "VLC function override registered");
    ok &= check(registration.address == 0x800703B4u, "override targets original VLC entry");
    ok &= check(registration.guard_words == 4 &&
                std::memcmp(registration.guard, expected_guard, sizeof(expected_guard)) == 0,
                "four-word overlay residency guard matches original MIPS");
    ok &= check(registration.credit == FO_CREDIT_SELF, "wrapper preserves original guest timing");
    ok &= check(std::strcmp(registration.id, "esvb.external-fmv:stella-vlc") == 0,
                "hook is package-gated under the external FMV plugin");

    ok &= run_valid_sector(0x80110000u, 0x2C60u, 11360u); /* VLCBUF0: live 0x38002C60 */
    ok &= run_valid_sector(0x80130000u, 0x2C80u, 11392u); /* VLCBUF1: live 0x38002C80 */
    ok &= run_rejected_sector(-1, 200, 0x2C60u, true); /* mixed LBA */
    ok &= run_rejected_sector(100, -1, 0x2C60u, true); /* missing word */
    ok &= run_rejected_sector(-1, -1, 0x2C60u, true, 0u); /* invalid zero generation */
    ok &= run_rejected_sector(-1, -1, 0xFFFFu, true); /* BCR range overflow */
    ok &= run_rejected_sector(-1, -1, 0u, true); /* zero MDEC DMA count */
    ok &= run_rejected_sector(-1, -1, 0x2C60u, true, 0x123456789ABCull,
                              0x40000000u); /* non-DECODE MDEC opcode */
    ok &= run_rejected_sector(-1, -1, 0x2C60u, false); /* tracking disabled */

    if (!ok) return 1;
    std::puts("PASS: STELLA VLC provenance transfer, ping-pong buffers and fail-closed bounds");
    return 0;
}
