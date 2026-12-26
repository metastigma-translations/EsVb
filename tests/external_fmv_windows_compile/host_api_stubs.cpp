#include "gpu_fmv_hd.h"
#include "mod_plugins.h"

extern "C" int gpu_fmv_hd_set_external_provider(const FmvHdExternalProvider *) { return 1; }
extern "C" void gpu_fmv_hd_set_external_provider_enabled(int) {}
extern "C" void gpu_fmv_hd_preload(void) {}
extern "C" int gpu_fmv_hd_decode_external_audio_sector(
    int, uint8_t, uint8_t, uint8_t, int16_t *, uint32_t) { return 0; }
extern "C" int gpu_fmv_hd_get_stella_stream_info(
    int32_t, FmvHdIndexHeader *header, uint32_t *audio_sector_count) {
    if (header) *header = {};
    if (audio_sector_count) *audio_sector_count = 0;
    return 0;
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
