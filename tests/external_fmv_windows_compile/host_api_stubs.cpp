#include "cpu_state.h"
#include "func_override.h"
#include "gpu_fmv_hd.h"
#include "mod_plugins.h"
#include "psx_memory.h"

extern "C" int gpu_fmv_hd_set_external_provider(const FmvHdExternalProvider *) { return 1; }
extern "C" void gpu_fmv_hd_set_external_provider_enabled(int) {}
extern "C" void gpu_fmv_hd_preload(void) {}
extern "C" int gpu_fmv_hd_decode_external_audio_sector(
    int, uint8_t, uint8_t, uint8_t, int16_t *, uint32_t) { return 0; }
extern "C" int psx_fmv_provenance_capture_set_enabled(int) { return 1; }
extern "C" int psx_fmv_provenance_capture_enabled(void) { return 1; }
extern "C" int psx_fmv_provenance_take_word(
    uint32_t, int32_t *lba, uint64_t *generation) {
    if (lba) *lba = -1;
    if (generation) *generation = 0;
    return 0;
}
extern "C" void psx_fmv_provenance_mark_cdrom_word(
    uint32_t, int32_t, uint64_t) {}
extern "C" uint32_t psx_mod_read_word(uint32_t) { return 0; }
extern "C" void func_override_call_original(CPUState *) {}
extern "C" int psx_mod_register_function_override(
    const char *, uint32_t, PSXModFunctionOverrideFn,
    const uint32_t *, int, int32_t) { return 1; }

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

int main() { return 0; }
