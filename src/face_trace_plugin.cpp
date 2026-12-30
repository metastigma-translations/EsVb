#include "cpu_state.h"
#include "mod_plugins.h"

#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <mutex>

namespace {
constexpr char kPluginId[] = "esvb.face-trace";
constexpr char kCommandName[] = "esvb_face_trace";
constexpr uint32_t kFunctionEntry = 0x8007A19Cu;
constexpr uint32_t kUploadFunctionEntry = 0x80081E1Cu;
constexpr uint32_t kLoadImageFunctionEntry = 0x80031348u;
constexpr uint32_t kStagingTogglePointer = 0x80085EB4u;
constexpr uint32_t kFrameStagingOffset = 0x4D58Cu;
constexpr uint32_t kSecondFrameStagingOffset = 0x4DD0Cu;
constexpr uint32_t kManagerPointer = 0x80086148u;
constexpr uint32_t kCharacterArrayOffset = 0x4D48u;
constexpr uint32_t kCharacterStride = 0x5C00u;
constexpr uint32_t kSelectorMapOffset = 0x1C00u;
constexpr uint32_t kFacePackOffset = 0x2C00u;
constexpr uint32_t kFaceIndexOffset = 0x22CEu;
constexpr uint32_t kSelectorCount = 68u;
constexpr int16_t kMinValidatedMapOffset = 0x0088;
constexpr int16_t kMaxValidatedMapOffset = 0x065B;
constexpr uint32_t kMainRamBytes = 0x00200000u;
constexpr size_t kTraceCapacity = 128;
constexpr uint32_t kDefaultDumpCount = 12;
constexpr uint32_t kMaxDumpCount = 12;

enum class TraceStatus : uint8_t {
    Ok = 0, NullCpu, SelectorOutOfRange, BadManager,
    BadCharacterAddress, BadMapOffset, BadSlot,
};

enum class TraceEvent : uint8_t {
    Selector = 0,
    Upload = 1,
    FrameImage = 2,
    PaletteImage = 3,
};

struct TraceRecord {
    uint64_t sequence = 0;
    TraceEvent event = TraceEvent::Selector;
    uint32_t character_index = 0;
    uint32_t logical_selector = 0;
    uint32_t manager = 0;
    uint32_t character_base = 0;
    uint32_t selector_entry_address = 0;
    uint32_t selected_slot_address = 0;
    uint32_t face_pack_address = 0;
    int16_t face_index = -1;
    int16_t descriptor_offset = -1;
    uint8_t frame_slot = 0xFF;
    uint32_t image_source_address = 0;
    uint16_t rect_x = 0;
    uint16_t rect_y = 0;
    uint16_t rect_width = 0;
    uint16_t rect_height = 0;
    TraceStatus status = TraceStatus::NullCpu;
};

struct PendingUpload {
    bool valid = false;
    uint32_t character_index = 0;
    uint32_t character_base = 0;
    uint32_t face_pack_address = 0;
    uint32_t frame_source_address = 0;
    uint32_t palette_source_address = 0;
    int16_t face_index = -1;
    uint8_t frame_slot = 0xFF;
    uint16_t frame_x = 0;
    uint16_t palette_x = 0;
};

std::mutex g_trace_mutex;
std::array<TraceRecord, kTraceCapacity> g_trace_records{};
PendingUpload g_pending_upload{};
uint64_t g_next_sequence = 1;
uint64_t g_total_calls = 0;
uint64_t g_valid_calls = 0;
int g_hook_registered = 0;
int g_upload_hook_registered = 0;
int g_load_image_hook_registered = 0;
int g_command_registered = 0;

bool is_main_ram_range(uint64_t address, uint32_t bytes) {
    if (address > 0xFFFFFFFFull) return false;
    const uint32_t guest_address = static_cast<uint32_t>(address);
    const uint32_t segment = guest_address & 0xE0000000u;
    const uint32_t physical = guest_address & 0x1FFFFFFFu;
    if (segment != 0x80000000u && segment != 0xA0000000u) return false;
    return physical <= kMainRamBytes && bytes <= kMainRamBytes - physical;
}

void store_record(TraceRecord record) {
    std::lock_guard<std::mutex> lock(g_trace_mutex);
    record.sequence = g_next_sequence++;
    g_trace_records[(record.sequence - 1u) % kTraceCapacity] = record;
    ++g_total_calls;
    if (record.status == TraceStatus::Ok) ++g_valid_calls;
}

void add_failure_counter(TraceStatus status) {
    switch (status) {
        case TraceStatus::NullCpu: psx_mod_counter_add("esvb.face-trace.bad_cpu", 1); break;
        case TraceStatus::SelectorOutOfRange: psx_mod_counter_add("esvb.face-trace.bad_selector", 1); break;
        case TraceStatus::BadManager: psx_mod_counter_add("esvb.face-trace.bad_manager", 1); break;
        case TraceStatus::BadCharacterAddress: psx_mod_counter_add("esvb.face-trace.bad_character", 1); break;
        case TraceStatus::BadMapOffset: psx_mod_counter_add("esvb.face-trace.bad_offset", 1); break;
        case TraceStatus::BadSlot: psx_mod_counter_add("esvb.face-trace.bad_slot", 1); break;
        case TraceStatus::Ok: break;
    }
}

const char* status_name(TraceStatus status) {
    switch (status) {
        case TraceStatus::Ok: return "ok";
        case TraceStatus::NullCpu: return "null-cpu";
        case TraceStatus::SelectorOutOfRange: return "selector-oob";
        case TraceStatus::BadManager: return "bad-manager";
        case TraceStatus::BadCharacterAddress: return "bad-character-base";
        case TraceStatus::BadMapOffset: return "bad-map-offset";
        case TraceStatus::BadSlot: return "bad-slot";
    }
    return "unknown";
}

void face_trace_entry(CPUState* cpu, uint32_t address) {
    (void)address;
    psx_mod_counter_add("esvb.face-trace.calls", 1);

    TraceRecord record{};
    record.status = TraceStatus::NullCpu;
    if (!cpu) {
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    // MIPS ABI at 0x8007A19C: a0 = character index, a1 = logical selector.
    // The native routine forwards the index in a2 to 0x80081E1C.
    record.character_index = cpu->gpr[4];
    record.logical_selector = cpu->gpr[5];
    if (record.logical_selector >= kSelectorCount) {
        record.status = TraceStatus::SelectorOutOfRange;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    record.manager = psx_mod_read_word(kManagerPointer);
    if (!is_main_ram_range(record.manager, 4)) {
        record.status = TraceStatus::BadManager;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    const uint64_t character_base =
        static_cast<uint64_t>(record.manager) + kCharacterArrayOffset +
        static_cast<uint64_t>(record.character_index) * kCharacterStride;
    if (!is_main_ram_range(character_base, kFacePackOffset + 0x800u)) {
        record.status = TraceStatus::BadCharacterAddress;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }
    record.character_base = static_cast<uint32_t>(character_base);
    record.face_pack_address = record.character_base + kFacePackOffset;

    // The selector table is BE16. MIPS LHU reads it little-endian, then the
    // original code swaps bytes and sign-extends the result.
    const uint32_t map_base = record.character_base + kSelectorMapOffset;
    record.selector_entry_address = map_base + record.logical_selector * 2u;
    const uint16_t raw_le = psx_mod_read_half(record.selector_entry_address);
    const uint16_t swapped = static_cast<uint16_t>((raw_le >> 8u) | (raw_le << 8u));
    record.descriptor_offset = static_cast<int16_t>(swapped);
    if (record.descriptor_offset < kMinValidatedMapOffset ||
        record.descriptor_offset > kMaxValidatedMapOffset) {
        record.status = TraceStatus::BadMapOffset;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    const uint64_t slot_address = static_cast<uint64_t>(map_base) +
                                  static_cast<uint16_t>(record.descriptor_offset);
    if (!is_main_ram_range(slot_address, 1)) {
        record.status = TraceStatus::BadCharacterAddress;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }
    record.selected_slot_address = static_cast<uint32_t>(slot_address);
    record.frame_slot = psx_mod_read_byte(record.selected_slot_address);
    if (record.frame_slot > 5u) {
        record.status = TraceStatus::BadSlot;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    // +0x22CE is loaded/stored as a signed halfword in the native overlay.
    record.face_index = static_cast<int16_t>(
        psx_mod_read_half(record.character_base + kFaceIndexOffset));
    record.status = TraceStatus::Ok;
    psx_mod_counter_add("esvb.face-trace.valid", 1);
    switch (record.frame_slot) {
        case 0: psx_mod_counter_add("esvb.face-trace.slot0", 1); break;
        case 1: psx_mod_counter_add("esvb.face-trace.slot1", 1); break;
        case 2: psx_mod_counter_add("esvb.face-trace.slot2", 1); break;
        case 3: psx_mod_counter_add("esvb.face-trace.slot3", 1); break;
        case 4: psx_mod_counter_add("esvb.face-trace.slot4", 1); break;
        case 5: psx_mod_counter_add("esvb.face-trace.slot5", 1); break;
    }
    store_record(record);
}


void face_upload_entry(CPUState* cpu, uint32_t address) {
    (void)address;
    psx_mod_counter_add("esvb.face-trace.upload_calls", 1);

    TraceRecord record{};
    record.event = TraceEvent::Upload;
    record.logical_selector = 0xFFFFFFFFu;
    record.descriptor_offset = -1;
    record.status = TraceStatus::NullCpu;
    if (!cpu) {
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    // Verified helper ABI at 0x80081E1C: a0 = Face pack, a1 = frame slot,
    // a2 = character index. This is the actual argument set consumed by the
    // decoder/LoadImage path, independently of the earlier selector lookup.
    record.face_pack_address = cpu->gpr[4];
    record.frame_slot = cpu->gpr[5] <= 0xFFu
        ? static_cast<uint8_t>(cpu->gpr[5]) : 0xFFu;
    record.character_index = cpu->gpr[6];
    if (record.frame_slot > 5u) {
        record.status = TraceStatus::BadSlot;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    record.manager = psx_mod_read_word(kManagerPointer);
    if (!is_main_ram_range(record.manager, 4)) {
        record.status = TraceStatus::BadManager;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    const uint64_t character_base =
        static_cast<uint64_t>(record.manager) + kCharacterArrayOffset +
        static_cast<uint64_t>(record.character_index) * kCharacterStride;
    if (!is_main_ram_range(character_base, kFacePackOffset + 0x800u)) {
        record.status = TraceStatus::BadCharacterAddress;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }
    record.character_base = static_cast<uint32_t>(character_base);
    const uint64_t expected_pack = character_base + kFacePackOffset;
    if (expected_pack != record.face_pack_address) {
        record.status = TraceStatus::BadCharacterAddress;
        add_failure_counter(record.status);
        store_record(record);
        return;
    }

    record.face_index = static_cast<int16_t>(
        psx_mod_read_half(record.character_base + kFaceIndexOffset));
    record.status = TraceStatus::Ok;
    psx_mod_counter_add("esvb.face-trace.upload_valid", 1);
    psx_mod_counter_add(record.character_index == 0u
        ? "esvb.face-trace.upload_lane0" : "esvb.face-trace.upload_lane1", 1);
    switch (record.frame_slot) {
        case 0: psx_mod_counter_add("esvb.face-trace.upload_slot0", 1); break;
        case 1: psx_mod_counter_add("esvb.face-trace.upload_slot1", 1); break;
        case 2: psx_mod_counter_add("esvb.face-trace.upload_slot2", 1); break;
        case 3: psx_mod_counter_add("esvb.face-trace.upload_slot3", 1); break;
        case 4: psx_mod_counter_add("esvb.face-trace.upload_slot4", 1); break;
        case 5: psx_mod_counter_add("esvb.face-trace.upload_slot5", 1); break;
    }

    // The helper reads this flag before toggling it and uses it to choose
    // manager+0x4D58C or manager+0x4DD0C as the 0x780-byte frame staging area.
    const uint32_t staging_toggle = psx_mod_read_word(kStagingTogglePointer);
    PendingUpload pending{};
    pending.valid = true;
    pending.character_index = record.character_index;
    pending.character_base = record.character_base;
    pending.face_pack_address = record.face_pack_address;
    pending.face_index = record.face_index;
    pending.frame_slot = record.frame_slot;
    pending.frame_source_address = record.manager +
        (staging_toggle == 1u ? kSecondFrameStagingOffset : kFrameStagingOffset);
    pending.palette_source_address = record.face_pack_address + 0x10u;
    pending.frame_x = record.character_index == 0u ? 0x388u : 0x39Cu;
    pending.palette_x = record.character_index == 0u ? 0x380u : 0x3A0u;
    {
        std::lock_guard<std::mutex> lock(g_trace_mutex);
        g_pending_upload = pending;
    }
    store_record(record);
}

void face_load_image_entry(CPUState* cpu, uint32_t address) {
    (void)address;
    if (!cpu) return;

    // LoadImage ABI: a0 = RECT*, a1 = source data pointer.
    const uint32_t rect_address = cpu->gpr[4];
    const uint32_t source_address = cpu->gpr[5];
    if (!is_main_ram_range(rect_address, 8)) return;

    PendingUpload pending{};
    {
        std::lock_guard<std::mutex> lock(g_trace_mutex);
        pending = g_pending_upload;
    }
    if (!pending.valid) return;

    TraceEvent event;
    if (source_address == pending.frame_source_address) {
        event = TraceEvent::FrameImage;
    } else if (source_address == pending.palette_source_address) {
        event = TraceEvent::PaletteImage;
    } else {
        return;
    }

    const uint16_t x = psx_mod_read_half(rect_address + 0u);
    const uint16_t y = psx_mod_read_half(rect_address + 2u);
    const uint16_t width = psx_mod_read_half(rect_address + 4u);
    const uint16_t height = psx_mod_read_half(rect_address + 6u);
    const bool frame_rect = x == pending.frame_x && y == 0xC8u &&
                            width == 0x14u && height == 0x30u;
    const bool palette_rect = x == pending.palette_x && y == 0xF8u &&
                              width == 0x20u && height == 1u;
    if ((event == TraceEvent::FrameImage && !frame_rect) ||
        (event == TraceEvent::PaletteImage && !palette_rect)) {
        psx_mod_counter_add("esvb.face-trace.loadimage_rect_mismatch", 1);
        return;
    }

    TraceRecord image_record{};
    image_record.event = event;
    image_record.character_index = pending.character_index;
    image_record.character_base = pending.character_base;
    image_record.face_pack_address = pending.face_pack_address;
    image_record.face_index = pending.face_index;
    image_record.frame_slot = pending.frame_slot;
    image_record.image_source_address = source_address;
    image_record.rect_x = x;
    image_record.rect_y = y;
    image_record.rect_width = width;
    image_record.rect_height = height;
    image_record.status = TraceStatus::Ok;
    psx_mod_counter_add(event == TraceEvent::FrameImage
        ? "esvb.face-trace.loadimage_frame" : "esvb.face-trace.loadimage_palette", 1);
    store_record(image_record);

    if (event == TraceEvent::PaletteImage) {
        std::lock_guard<std::mutex> lock(g_trace_mutex);
        g_pending_upload.valid = false;
    }
}

int face_trace_command(const char* args, char* reply, int capacity) {
    if (!reply || capacity <= 0) return -1;
    reply[0] = '\0';

    uint32_t requested = kDefaultDumpCount;
    if (args && *args) {
        char* end = nullptr;
        const unsigned long parsed = std::strtoul(args, &end, 10);
        if (end != args && (*end == '\0' || *end == ' ') && parsed > 0ul)
            requested = static_cast<uint32_t>(parsed);
    }
    if (requested > kMaxDumpCount) requested = kMaxDumpCount;

    std::lock_guard<std::mutex> lock(g_trace_mutex);
    const uint64_t latest = g_next_sequence - 1u;
    const uint64_t earliest = latest > kTraceCapacity ? latest - kTraceCapacity + 1u : 1u;
    const uint64_t first = latest >= requested ? latest - requested + 1u : 1u;

    int used = std::snprintf(reply, static_cast<size_t>(capacity),
        "registered: selector_hook=%d upload_hook=%d loadimage_hook=%d command=%d; events=%llu valid=%llu; showing=%llu\n",
        g_hook_registered, g_upload_hook_registered, g_load_image_hook_registered, g_command_registered,
        static_cast<unsigned long long>(g_total_calls),
        static_cast<unsigned long long>(g_valid_calls),
        static_cast<unsigned long long>(latest >= first ? latest - first + 1u : 0u));
    if (used < 0 || used >= capacity) return used;

    for (uint64_t sequence = first; sequence <= latest && sequence >= earliest; ++sequence) {
        const TraceRecord& record = g_trace_records[(sequence - 1u) % kTraceCapacity];
        if (record.sequence != sequence) continue;
        const char* status = status_name(record.status);
        const unsigned face_resource = record.face_index >= 0 && record.face_index < 50
            ? 215u + static_cast<unsigned>(record.face_index) : 0u;
        const unsigned map_resource = record.face_index >= 0 && record.face_index < 50
            ? 357u + static_cast<unsigned>(record.face_index) : 0u;
        const bool secondary_lane = record.character_index != 0u;
        const unsigned image_x = secondary_lane ? 0x39Cu : 0x388u;
        const unsigned palette_x = secondary_lane ? 0x3A0u : 0x380u;
        const int remaining = capacity - used;
        if (remaining <= 1) break;
        int line = 0;
        if (record.event == TraceEvent::Selector) {
            line = std::snprintf(reply + used, static_cast<size_t>(remaining),
                "#%llu SELECT char=%u lane=%u face=%d(faceRes=%u mapRes=%u) selector=%u off=0x%04X slot=%u image=(0x%03X,0x0C8,0x14,0x30) palette=(0x%03X,0x0F8,0x20,0x01) pack=0x%08X map=0x%08X entry=0x%08X slotAddr=0x%08X status=%s\n",
                static_cast<unsigned long long>(record.sequence),
                record.character_index, secondary_lane ? 1u : 0u,
                record.face_index, face_resource, map_resource,
                record.logical_selector, static_cast<unsigned>(record.descriptor_offset),
                static_cast<unsigned>(record.frame_slot), image_x, palette_x,
                record.face_pack_address, record.character_base + kSelectorMapOffset,
                record.selector_entry_address, record.selected_slot_address, status);
        } else if (record.event == TraceEvent::Upload) {
            line = std::snprintf(reply + used, static_cast<size_t>(remaining),
                "#%llu UPLOAD char=%u lane=%u face=%d(faceRes=%u mapRes=%u) slot=%u image=(0x%03X,0x0C8,0x14,0x30) palette=(0x%03X,0x0F8,0x20,0x01) pack=0x%08X status=%s\n",
                static_cast<unsigned long long>(record.sequence),
                record.character_index, secondary_lane ? 1u : 0u,
                record.face_index, face_resource, map_resource,
                static_cast<unsigned>(record.frame_slot), image_x, palette_x,
                record.face_pack_address, status);
        } else {
            const char* kind = record.event == TraceEvent::FrameImage ? "FRAME" : "CLUT";
            line = std::snprintf(reply + used, static_cast<size_t>(remaining),
                "#%llu %s char=%u lane=%u face=%d(faceRes=%u mapRes=%u) slot=%u rect=(0x%03X,0x%03X,0x%02X,0x%02X) source=0x%08X pack=0x%08X status=%s\n",
                static_cast<unsigned long long>(record.sequence), kind,
                record.character_index, secondary_lane ? 1u : 0u,
                record.face_index, face_resource, map_resource,
                static_cast<unsigned>(record.frame_slot),
                static_cast<unsigned>(record.rect_x), static_cast<unsigned>(record.rect_y),
                static_cast<unsigned>(record.rect_width), static_cast<unsigned>(record.rect_height),
                record.image_source_address, record.face_pack_address, status);
        }
        if (line < 0 || line >= remaining) break;
        used += line;
    }
    return 0;
}
} // namespace

PSX_MOD_CONSTRUCTOR(esvb_register_face_trace_plugin) {
    g_hook_registered = psx_mod_register_function_entry_plugin(
        kPluginId, kFunctionEntry, face_trace_entry);
    g_upload_hook_registered = psx_mod_register_function_entry_plugin(
        kPluginId, kUploadFunctionEntry, face_upload_entry);
    g_load_image_hook_registered = psx_mod_register_function_entry_plugin(
        kPluginId, kLoadImageFunctionEntry, face_load_image_entry);
    g_command_registered = psx_mod_register_command(
        kCommandName, face_trace_command);
}
