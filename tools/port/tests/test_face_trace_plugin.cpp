#include "cpu_state.h"
#include "mod_plugins.h"

#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <vector>

namespace {
constexpr uint32_t kFunction = 0x8007A19Cu;
constexpr uint32_t kUploadFunction = 0x80081E1Cu;
constexpr uint32_t kLoadImageFunction = 0x80031348u;
constexpr uint32_t kStagingToggle = 0x80085EB4u;
constexpr uint32_t kRectAddress = 0x800A4000u;
constexpr uint32_t kManagerGlobal = 0x80086148u;
constexpr uint32_t kManager = 0x800A0000u;
constexpr uint32_t kIndex = 2u;
constexpr uint32_t kSelector = 37u;
constexpr uint32_t kOffset = 0x0090u;
constexpr uint32_t kSlot = 4u;
std::vector<uint8_t>& ram() { static std::vector<uint8_t> value(0x200000u, 0); return value; }
std::map<std::string, uint64_t>& counters() { static std::map<std::string, uint64_t> value; return value; }
std::string& registered_plugin() { static std::string value; return value; }
std::string& registered_command() { static std::string value; return value; }
std::map<uint32_t, PSXModFunctionEntryCallback>& registered_hooks() {
    static std::map<uint32_t, PSXModFunctionEntryCallback> value;
    return value;
}
PSXModFunctionEntryCallback registered_hook(uint32_t address) {
    const auto found = registered_hooks().find(address);
    return found == registered_hooks().end() ? nullptr : found->second;
}
PSXModCommandFn& registered_command_fn() { static PSXModCommandFn value = nullptr; return value; }

void put_byte(uint32_t address, uint8_t value) { ram()[address & 0x1FFFFFu] = value; }
void put_half_le(uint32_t address, uint16_t value) {
    put_byte(address, static_cast<uint8_t>(value));
    put_byte(address + 1u, static_cast<uint8_t>(value >> 8u));
}
void put_word_le(uint32_t address, uint32_t value) {
    put_half_le(address, static_cast<uint16_t>(value));
    put_half_le(address + 2u, static_cast<uint16_t>(value >> 16u));
}
void put_rect(uint32_t address, uint16_t x, uint16_t y, uint16_t width, uint16_t height) {
    put_half_le(address + 0u, x);
    put_half_le(address + 2u, y);
    put_half_le(address + 4u, width);
    put_half_le(address + 6u, height);
}
uint32_t character_base(uint32_t index = kIndex) { return kManager + 0x4D48u + index * 0x5C00u; }
}

extern "C" int psx_mod_register_function_entry_plugin(const char* id, uint32_t address, PSXModFunctionEntryCallback cb) {
    assert(registered_plugin().empty() || registered_plugin() == id);
    registered_plugin() = id;
    registered_hooks()[address] = cb;
    return cb ? 1 : 0;
}
extern "C" int psx_mod_register_command(const char* name, PSXModCommandFn cb) {
    registered_command() = name; registered_command_fn() = cb; return cb ? 1 : 0;
}
extern "C" void psx_mod_counter_add(const char* name, uint32_t delta) { counters()[name] += delta; }
extern "C" uint8_t psx_mod_read_byte(uint32_t address) { return ram()[address & 0x1FFFFFu]; }
extern "C" uint16_t psx_mod_read_half(uint32_t address) {
    return static_cast<uint16_t>(psx_mod_read_byte(address) | (uint16_t(psx_mod_read_byte(address + 1u)) << 8u));
}
extern "C" uint32_t psx_mod_read_word(uint32_t address) {
    return uint32_t(psx_mod_read_half(address)) | (uint32_t(psx_mod_read_half(address + 2u)) << 16u);
}

int main() {
    assert(registered_plugin() == "esvb.face-trace");
    assert(registered_hook(kFunction));
    assert(registered_hook(kUploadFunction));
    assert(registered_hook(kLoadImageFunction));
    assert(registered_command() == "esvb_face_trace" && registered_command_fn());

    put_word_le(kManagerGlobal, kManager);
    put_half_le(character_base() + 0x22CEu, 17u);
    const uint32_t map_base = character_base() + 0x1C00u;
    const uint32_t entry_address = map_base + kSelector * 2u;
    // The guest LHU sees these bytes as 0x9000 and byte-swaps to 0x0090.
    put_byte(entry_address, static_cast<uint8_t>(kOffset >> 8u));
    put_byte(entry_address + 1u, static_cast<uint8_t>(kOffset));
    put_byte(map_base + kOffset, static_cast<uint8_t>(kSlot));

    const auto ram_before = ram();
    CPUState cpu{};
    cpu.gpr[4] = kIndex;
    cpu.gpr[5] = kSelector;
    registered_hook(kFunction)(&cpu, kFunction);
    assert(cpu.gpr[4] == kIndex && cpu.gpr[5] == kSelector);
    assert(ram() == ram_before); // the observer must not change guest RAM
    assert(counters()["esvb.face-trace.calls"] == 1);
    assert(counters()["esvb.face-trace.valid"] == 1);
    assert(counters()["esvb.face-trace.slot4"] == 1);

    char reply[4096]{};
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#1 SELECT char=2 lane=1 face=17(faceRes=232 mapRes=374) selector=37 off=0x0090 slot=4 image=(0x39C,0x0C8,0x14,0x30) palette=(0x3A0,0x0F8,0x20,0x01)") != nullptr);

    // The next native entry receives the actual pack pointer, slot and placement index.
    cpu.gpr[4] = character_base() + 0x2C00u;
    cpu.gpr[5] = kSlot;
    cpu.gpr[6] = kIndex;
    const auto ram_before_upload = ram();
    registered_hook(kUploadFunction)(&cpu, kUploadFunction);
    assert(cpu.gpr[4] == character_base() + 0x2C00u && cpu.gpr[5] == kSlot && cpu.gpr[6] == kIndex);
    assert(ram() == ram_before_upload);
    assert(counters()["esvb.face-trace.upload_calls"] == 1);
    assert(counters()["esvb.face-trace.upload_valid"] == 1);
    assert(counters()["esvb.face-trace.upload_slot4"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#2 UPLOAD char=2 lane=1 face=17(faceRes=232 mapRes=374) slot=4 image=(0x39C,0x0C8,0x14,0x30) palette=(0x3A0,0x0F8,0x20,0x01)") != nullptr);

    // LoadImage gets RECT* in a0 and source data in a1. The pending Face helper
    // selected manager+0x4D58C because the original toggle was zero.
    put_rect(kRectAddress, 0x39C, 0xC8, 0x14, 0x30);
    cpu.gpr[4] = kRectAddress;
    cpu.gpr[5] = kManager + 0x4D58Cu;
    const auto ram_before_frame_image = ram();
    registered_hook(kLoadImageFunction)(&cpu, kLoadImageFunction);
    assert(cpu.gpr[4] == kRectAddress && cpu.gpr[5] == kManager + 0x4D58Cu);
    assert(ram() == ram_before_frame_image);
    assert(counters()["esvb.face-trace.loadimage_frame"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#3 FRAME char=2 lane=1 face=17(faceRes=232 mapRes=374) slot=4 rect=(0x39C,0x0C8,0x14,0x30) source=0x800ED58C") != nullptr);

    put_rect(kRectAddress, 0x3A0, 0xF8, 0x20, 1);
    cpu.gpr[4] = kRectAddress;
    cpu.gpr[5] = character_base() + 0x2C00u + 0x10u;
    const auto ram_before_palette_image = ram();
    registered_hook(kLoadImageFunction)(&cpu, kLoadImageFunction);
    assert(cpu.gpr[4] == kRectAddress && cpu.gpr[5] == character_base() + 0x2C00u + 0x10u);
    assert(ram() == ram_before_palette_image);
    assert(counters()["esvb.face-trace.loadimage_palette"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#4 CLUT char=2 lane=1 face=17(faceRes=232 mapRes=374) slot=4 rect=(0x3A0,0x0F8,0x20,0x01)") != nullptr);

    // The native helper uses a second VRAM placement only for index zero.
    const uint32_t first_character = character_base(0);
    put_half_le(first_character + 0x22CEu, 18u);
    const uint32_t first_map = first_character + 0x1C00u;
    const uint32_t first_entry = first_map + kSelector * 2u;
    put_byte(first_entry, static_cast<uint8_t>(kOffset >> 8u));
    put_byte(first_entry + 1u, static_cast<uint8_t>(kOffset));
    put_byte(first_map + kOffset, 2u);
    cpu.gpr[4] = 0u;
    cpu.gpr[5] = kSelector;
    registered_hook(kFunction)(&cpu, kFunction);
    assert(cpu.gpr[4] == 0u && cpu.gpr[5] == kSelector);
    assert(counters()["esvb.face-trace.slot2"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#5 SELECT char=0 lane=0 face=18(faceRes=233 mapRes=375) selector=37 off=0x0090 slot=2 image=(0x388,0x0C8,0x14,0x30) palette=(0x380,0x0F8,0x20,0x01)") != nullptr);

    put_word_le(kStagingToggle, 1u); // original helper toggled after the prior decode
    cpu.gpr[4] = first_character + 0x2C00u;
    cpu.gpr[5] = 2u;
    cpu.gpr[6] = 0u;
    const auto ram_before_first_upload = ram();
    registered_hook(kUploadFunction)(&cpu, kUploadFunction);
    assert(cpu.gpr[4] == first_character + 0x2C00u && cpu.gpr[5] == 2u && cpu.gpr[6] == 0u);
    assert(ram() == ram_before_first_upload);
    assert(counters()["esvb.face-trace.upload_slot2"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#6 UPLOAD char=0 lane=0 face=18(faceRes=233 mapRes=375) slot=2 image=(0x388,0x0C8,0x14,0x30) palette=(0x380,0x0F8,0x20,0x01)") != nullptr);

    put_rect(kRectAddress, 0x388, 0xC8, 0x14, 0x30);
    cpu.gpr[4] = kRectAddress;
    cpu.gpr[5] = kManager + 0x4DD0Cu;
    registered_hook(kLoadImageFunction)(&cpu, kLoadImageFunction);
    assert(counters()["esvb.face-trace.loadimage_frame"] == 2);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#7 FRAME char=0 lane=0 face=18(faceRes=233 mapRes=375) slot=2 rect=(0x388,0x0C8,0x14,0x30) source=0x800EDD0C") != nullptr);

    put_rect(kRectAddress, 0x380, 0xF8, 0x20, 1);
    cpu.gpr[4] = kRectAddress;
    cpu.gpr[5] = first_character + 0x2C00u + 0x10u;
    registered_hook(kLoadImageFunction)(&cpu, kLoadImageFunction);
    assert(counters()["esvb.face-trace.loadimage_palette"] == 2);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "#8 CLUT char=0 lane=0 face=18(faceRes=233 mapRes=375) slot=2 rect=(0x380,0x0F8,0x20,0x01)") != nullptr);

    cpu.gpr[5] = 68;
    registered_hook(kFunction)(&cpu, kFunction);
    assert(counters()["esvb.face-trace.bad_selector"] == 1);
    assert(registered_command_fn()("8", reply, sizeof(reply)) == 0);
    assert(std::strstr(reply, "selector=68") != nullptr);

    std::puts("face_trace_plugin test: PASS (all three entry hooks, selector/upload/LoadImage agreement, both VRAM lanes, read-only, guards)");
    return 0;
}
