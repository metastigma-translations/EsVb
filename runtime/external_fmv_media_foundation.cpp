#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <mfapi.h>
#include <mferror.h>
#include <mfidl.h>
#include <mfobjects.h>
#include <mfreadwrite.h>
#include <propvarutil.h>

#include "gpu_fmv_hd.h"
#include "psx_memory.h"
#include "mod_plugins.h"

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <limits>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_map>
#include <utility>
#include <vector>

namespace {

constexpr uint32_t kAudioFramesPerXaSector = 4704u; /* 4032 @ 37.8 kHz -> 44.1 kHz */
constexpr uint32_t kMaxAudioSectors = 2048u; /* Covers the longest supplied stream. */
constexpr uint32_t kMaxVideoDimension = 8192u;

class ComApartment {
public:
    ComApartment() : hr_(CoInitializeEx(nullptr, COINIT_MULTITHREADED)) {}
    ~ComApartment() {
        if (SUCCEEDED(hr_)) CoUninitialize();
    }
    bool ok() const { return SUCCEEDED(hr_) || hr_ == RPC_E_CHANGED_MODE; }
private:
    HRESULT hr_;
};

std::once_flag g_mf_once;
HRESULT g_mf_startup = E_FAIL;
std::mutex g_movies_mutex;

struct MovieState {
    std::wstring path;
    uint32_t expected_audio_sectors = 0;
    int width = 0;
    int height = 0;
    LONG stride = 0;
    std::vector<int16_t> audio;
    bool audio_ready = false;
    std::mutex video_mutex;
    IMFSourceReader *video_reader = nullptr;
    bool video_pts_valid = false;
    LONGLONG last_video_pts_100ns = 0;

    ~MovieState() {
        if (video_reader) {
            video_reader->Release();
            video_reader = nullptr;
        }
    }
};

std::unordered_map<std::string, std::shared_ptr<MovieState>> g_movies;

void ensure_mf_started() {
    std::call_once(g_mf_once, [] {
        g_mf_startup = MFStartup(MF_VERSION, MFSTARTUP_FULL);
    });
}

std::wstring utf8_to_wide(const char *text) {
    if (!text || !*text) return {};
    const int needed = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS,
                                           text, -1, nullptr, 0);
    if (needed <= 1) return {};
    std::wstring result(static_cast<size_t>(needed), L'\0');
    if (!MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, text, -1,
                             result.data(), needed)) return {};
    result.resize(static_cast<size_t>(needed - 1));
    return result;
}

std::string wide_to_utf8(const std::wstring &text) {
    if (text.empty()) return {};
    const int needed = WideCharToMultiByte(CP_UTF8, 0, text.data(),
                                           static_cast<int>(text.size()),
                                           nullptr, 0, nullptr, nullptr);
    if (needed <= 0) return {};
    std::string result(static_cast<size_t>(needed), '\0');
    if (!WideCharToMultiByte(CP_UTF8, 0, text.data(),
                             static_cast<int>(text.size()),
                             result.data(), needed, nullptr, nullptr)) return {};
    return result;
}

std::string normalize_key(std::string value) {
    for (char &ch : value) {
        if (ch == '\\') ch = '/';
        if (ch >= 'A' && ch <= 'Z') ch = static_cast<char>(ch - 'A' + 'a');
    }
    while (value.size() > 1 && value.back() == '/') value.pop_back();
    return value;
}

HRESULT create_source_reader(const std::wstring &path, bool video_processing,
                             IMFSourceReader **out) {
    if (!out) return E_POINTER;
    *out = nullptr;
    IMFAttributes *attributes = nullptr;
    HRESULT hr = MFCreateAttributes(&attributes, video_processing ? 2 : 1);
    if (FAILED(hr)) return hr;
    if (video_processing)
        hr = attributes->SetUINT32(MF_SOURCE_READER_ENABLE_VIDEO_PROCESSING, TRUE);
    if (SUCCEEDED(hr))
        hr = MFCreateSourceReaderFromURL(path.c_str(), attributes, out);
    attributes->Release();
    return hr;
}

HRESULT select_video_rgb32(IMFSourceReader *reader, int *width,
                           int *height, LONG *stride) {
    if (!reader || !width || !height || !stride) return E_POINTER;
    HRESULT hr = reader->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS, FALSE);
    if (SUCCEEDED(hr))
        hr = reader->SetStreamSelection(MF_SOURCE_READER_FIRST_VIDEO_STREAM, TRUE);

    IMFMediaType *requested = nullptr;
    if (SUCCEEDED(hr)) hr = MFCreateMediaType(&requested);
    if (SUCCEEDED(hr)) hr = requested->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video);
    if (SUCCEEDED(hr)) hr = requested->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_RGB32);
    if (SUCCEEDED(hr))
        hr = reader->SetCurrentMediaType(MF_SOURCE_READER_FIRST_VIDEO_STREAM,
                                         nullptr, requested);
    if (requested) requested->Release();

    IMFMediaType *actual = nullptr;
    if (SUCCEEDED(hr))
        hr = reader->GetCurrentMediaType(MF_SOURCE_READER_FIRST_VIDEO_STREAM, &actual);
    UINT32 w = 0, h = 0, raw_stride = 0;
    if (SUCCEEDED(hr)) hr = MFGetAttributeSize(actual, MF_MT_FRAME_SIZE, &w, &h);
    if (SUCCEEDED(hr)) {
        if (FAILED(actual->GetUINT32(MF_MT_DEFAULT_STRIDE, &raw_stride)))
            raw_stride = w * 4u;
        *width = static_cast<int>(w);
        *height = static_cast<int>(h);
        *stride = static_cast<LONG>(raw_stride);
        if (*stride == 0) *stride = static_cast<LONG>(w * 4u);
        if (!w || !h || w > kMaxVideoDimension || h > kMaxVideoDimension ||
            static_cast<uint64_t>(std::abs(*stride)) < static_cast<uint64_t>(w) * 4u)
            hr = MF_E_INVALIDMEDIATYPE;
    }
    if (actual) actual->Release();
    return hr;
}

bool probe_video(const std::wstring &path, int *width, int *height, LONG *stride) {
    IMFSourceReader *reader = nullptr;
    HRESULT hr = create_source_reader(path, true, &reader);
    if (SUCCEEDED(hr)) hr = select_video_rgb32(reader, width, height, stride);
    if (reader) reader->Release();
    return SUCCEEDED(hr);
}

bool decode_audio_track(const std::wstring &path, uint32_t sectors,
                        std::vector<int16_t> *pcm) {
    if (!pcm || !sectors || sectors > kMaxAudioSectors) return false;
    const uint64_t expected_frames64 =
        static_cast<uint64_t>(sectors) * kAudioFramesPerXaSector;
    if (expected_frames64 > std::numeric_limits<size_t>::max() / 2u) return false;
    const size_t expected_samples = static_cast<size_t>(expected_frames64) * 2u;

    IMFSourceReader *reader = nullptr;
    HRESULT hr = create_source_reader(path, false, &reader);
    if (FAILED(hr) || !reader) return false;

    hr = reader->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS, FALSE);
    if (SUCCEEDED(hr))
        hr = reader->SetStreamSelection(MF_SOURCE_READER_FIRST_AUDIO_STREAM, TRUE);

    IMFMediaType *requested = nullptr;
    if (SUCCEEDED(hr)) hr = MFCreateMediaType(&requested);
    if (SUCCEEDED(hr)) hr = requested->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio);
    if (SUCCEEDED(hr)) hr = requested->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_PCM);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS, 2);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND, 44100);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE, 16);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_AUDIO_BLOCK_ALIGNMENT, 4);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND, 176400);
    if (SUCCEEDED(hr)) hr = requested->SetUINT32(MF_MT_ALL_SAMPLES_INDEPENDENT, TRUE);
    if (SUCCEEDED(hr))
        hr = reader->SetCurrentMediaType(MF_SOURCE_READER_FIRST_AUDIO_STREAM,
                                         nullptr, requested);
    if (requested) requested->Release();

    std::vector<int16_t> decoded;
    if (SUCCEEDED(hr)) {
        decoded.reserve(expected_samples);
        for (uint32_t iteration = 0; iteration < 100000u; ++iteration) {
            DWORD actual_stream = 0, flags = 0;
            LONGLONG timestamp = 0;
            IMFSample *sample = nullptr;
            hr = reader->ReadSample(MF_SOURCE_READER_FIRST_AUDIO_STREAM, 0,
                                    &actual_stream, &flags, &timestamp, &sample);
            if (FAILED(hr)) {
                if (sample) sample->Release();
                break;
            }
            if (sample) {
                IMFMediaBuffer *buffer = nullptr;
                HRESULT sample_hr = sample->ConvertToContiguousBuffer(&buffer);
                if (SUCCEEDED(sample_hr)) {
                    BYTE *bytes = nullptr;
                    DWORD maximum = 0, current = 0;
                    sample_hr = buffer->Lock(&bytes, &maximum, &current);
                    if (SUCCEEDED(sample_hr)) {
                        if ((current % 4u) != 0u) sample_hr = MF_E_INVALIDMEDIATYPE;
                        else {
                            const size_t samples = static_cast<size_t>(current / 2u);
                            if (decoded.size() > expected_samples + 4704u * 2u ||
                                samples > expected_samples + 4704u * 2u - decoded.size())
                                sample_hr = MF_E_INVALIDMEDIATYPE;
                            else {
                                const int16_t *begin = reinterpret_cast<const int16_t *>(bytes);
                                decoded.insert(decoded.end(), begin, begin + samples);
                            }
                        }
                        buffer->Unlock();
                    }
                    buffer->Release();
                }
                sample->Release();
                if (FAILED(sample_hr)) { hr = sample_hr; break; }
            }
            /* Some Source Readers return the final valid sample together with
             * END_OF_STREAM. Account for it before terminating the loop. */
            if (flags & MF_SOURCE_READERF_ENDOFSTREAM) {
                hr = S_OK;
                break;
            }
        }
    }

    reader->Release();
    if (FAILED(hr) || decoded.size() < expected_samples) return false;
    decoded.resize(expected_samples); /* Ignore encoder padding beyond the disc span. */
    *pcm = std::move(decoded);
    return true;
}

std::shared_ptr<MovieState> find_movie(const char *movie_dir) {
    if (!movie_dir) return {};
    const std::string key = normalize_key(movie_dir);
    std::lock_guard<std::mutex> guard(g_movies_mutex);
    const auto it = g_movies.find(key);
    return it == g_movies.end() ? std::shared_ptr<MovieState>{} : it->second;
}

int mf_prepare_movie(const char *movie_dir, const FmvHdIndexHeader *index,
                     uint32_t audio_sectors, int *has_audio) {
    if (has_audio) *has_audio = 0;
    if (!movie_dir || !index || std::memcmp(index->magic, "FMVHD003", 8) != 0)
        return 0;
    const std::string key = normalize_key(movie_dir);
    if (key.empty()) return 0;
    if (auto existing = find_movie(movie_dir)) {
        if (has_audio) *has_audio = existing->audio_ready ? 1 : 0;
        return 1;
    }

    ComApartment com;
    if (!com.ok()) return 0;
    ensure_mf_started();
    if (FAILED(g_mf_startup)) return 0;

    auto state = std::make_shared<MovieState>();
    state->path = utf8_to_wide(movie_dir);
    state->path += L"\\movie.mp4";
    if (state->path.empty() || GetFileAttributesW(state->path.c_str()) == INVALID_FILE_ATTRIBUTES)
        return 0;

    if (!probe_video(state->path, &state->width, &state->height, &state->stride))
        return 0;

    state->expected_audio_sectors = audio_sectors;
    if (audio_sectors) {
        state->audio_ready = decode_audio_track(state->path, audio_sectors, &state->audio);
    }

    {
        std::lock_guard<std::mutex> guard(g_movies_mutex);
        const auto inserted = g_movies.emplace(key, state);
        if (!inserted.second) state = inserted.first->second;
    }
    if (has_audio) *has_audio = state->audio_ready ? 1 : 0;
    std::fprintf(stdout, "psxrecomp: external FMV prepared %s (video%s)\n",
                 movie_dir, state->audio_ready ? ", AAC audio" : ", native XA audio");
    return 1;
}

int mf_decode_video_frame(const char *movie_dir, uint32_t frame,
                          uint32_t fps_num, uint32_t fps_den,
                          uint8_t **rgba, int *width, int *height) {
    if (rgba) *rgba = nullptr;
    if (width) *width = 0;
    if (height) *height = 0;
    if (!rgba || !width || !height || !fps_num || !fps_den) return 0;
    auto state = find_movie(movie_dir);
    if (!state) return 0;

    ComApartment com;
    if (!com.ok()) return 0;
    std::lock_guard<std::mutex> video_guard(state->video_mutex);
    if (!state->video_reader) {
        if (FAILED(create_source_reader(state->path, true, &state->video_reader)) ||
            !state->video_reader ||
            FAILED(select_video_rgb32(state->video_reader, &state->width,
                                      &state->height, &state->stride))) {
            if (state->video_reader) {
                state->video_reader->Release();
                state->video_reader = nullptr;
            }
            return 0;
        }
    }

    const uint64_t target64 =
        (static_cast<uint64_t>(frame) * 10000000ull * fps_den) / fps_num;
    if (target64 > static_cast<uint64_t>(std::numeric_limits<LONGLONG>::max()))
        return 0;

    /* Decode the normal look-ahead ring sequentially. Seeking for every frame
     * would make the Source Reader repeatedly decode the same H.264 GOP.
     * Reposition only when the worker requests an older frame or a large jump. */
    constexpr LONGLONG kMaxSequentialGap100ns = 2ll * 10000000ll;
    const LONGLONG target_pts = static_cast<LONGLONG>(target64);
    const bool need_seek = !state->video_pts_valid ||
        target_pts <= state->last_video_pts_100ns ||
        target_pts - state->last_video_pts_100ns > kMaxSequentialGap100ns;
    HRESULT hr = S_OK;
    if (need_seek) {
        PROPVARIANT position;
        PropVariantInit(&position);
        position.vt = VT_I8;
        position.hVal.QuadPart = target_pts;
        hr = state->video_reader->SetCurrentPosition(GUID_NULL, position);
        PropVariantClear(&position);
        if (FAILED(hr)) {
            state->video_pts_valid = false;
            return 0;
        }
        state->video_pts_valid = false;
    }

    IMFSample *selected = nullptr;
    for (uint32_t attempt = 0; attempt < 4096u; ++attempt) {
        DWORD actual_stream = 0, flags = 0;
        LONGLONG sample_time = 0;
        IMFSample *sample = nullptr;
        hr = state->video_reader->ReadSample(MF_SOURCE_READER_FIRST_VIDEO_STREAM, 0,
            &actual_stream, &flags, &sample_time, &sample);
        if (FAILED(hr)) {
            if (sample) sample->Release();
            state->video_pts_valid = false;
            break;
        }
        if (sample && sample_time >= target_pts) {
            selected = sample;
            state->last_video_pts_100ns = sample_time;
            state->video_pts_valid = true;
            break;
        }
        if (sample) sample->Release();
        if (flags & MF_SOURCE_READERF_ENDOFSTREAM) {
            state->video_pts_valid = false;
            break;
        }
    }
    if (!selected) return 0;

    IMFMediaBuffer *buffer = nullptr;
    hr = selected->ConvertToContiguousBuffer(&buffer);
    selected->Release();
    if (FAILED(hr) || !buffer) return 0;

    BYTE *source = nullptr;
    DWORD maximum = 0, current = 0;
    hr = buffer->Lock(&source, &maximum, &current);
    if (FAILED(hr)) { buffer->Release(); return 0; }

    const uint32_t w = static_cast<uint32_t>(state->width);
    const uint32_t h = static_cast<uint32_t>(state->height);
    const uint64_t row_bytes = static_cast<uint64_t>(w) * 4u;
    const uint64_t stride_abs = static_cast<uint64_t>(std::abs(state->stride));
    const uint64_t needed = stride_abs * h;
    uint8_t *output = nullptr;
    if (w && h && stride_abs >= row_bytes && needed <= current &&
        row_bytes * h <= 256ull * 1024ull * 1024ull) {
        output = static_cast<uint8_t *>(std::malloc(static_cast<size_t>(row_bytes * h)));
        if (output) {
            for (uint32_t y = 0; y < h; ++y) {
                const uint32_t source_y = state->stride < 0 ? (h - 1u - y) : y;
                const BYTE *src = source + static_cast<size_t>(source_y * stride_abs);
                uint8_t *dst = output + static_cast<size_t>(y * row_bytes);
                for (uint32_t x = 0; x < w; ++x) {
                    dst[x * 4u + 0u] = src[x * 4u + 2u];
                    dst[x * 4u + 1u] = src[x * 4u + 1u];
                    dst[x * 4u + 2u] = src[x * 4u + 0u];
                    dst[x * 4u + 3u] = 255u;
                }
            }
        }
    }

    buffer->Unlock();
    buffer->Release();
    if (!output) return 0;
    *rgba = output;
    *width = state->width;
    *height = state->height;
    return 1;
}

int mf_decode_audio_sector(const char *movie_dir, uint32_t sector,
                           int16_t *stereo, uint32_t frames) {
    if (!stereo || frames != kAudioFramesPerXaSector) return 0;
    auto state = find_movie(movie_dir);
    if (!state || !state->audio_ready || sector >= state->expected_audio_sectors)
        return 0;
    const uint64_t first_frame = static_cast<uint64_t>(sector) * frames;
    const uint64_t first_sample = first_frame * 2u;
    const uint64_t sample_count = static_cast<uint64_t>(frames) * 2u;
    if (first_sample + sample_count > state->audio.size()) return 0;
    std::memcpy(stereo, state->audio.data() + first_sample,
                static_cast<size_t>(sample_count * sizeof(int16_t)));
    return 1;
}

void mf_release_movie(const char *movie_dir) {
    /* Presenter shutdown releases only the video reader. Keep predecoded audio
     * prepared during Mods activation across renderer/window recreation. */
    auto state = find_movie(movie_dir);
    if (!state) return;

    IMFSourceReader *reader = nullptr;
    {
        std::lock_guard<std::mutex> guard(state->video_mutex);
        reader = state->video_reader;
        state->video_reader = nullptr;
    }
    if (!reader) return;

    /* Source Reader was created on an FMV worker's MTA thread. Release it on
     * an MTA thread too; the next present lazily creates a replacement reader. */
    std::thread releaser([reader] {
        ComApartment com;
        reader->Release();
    });
    releaser.join();
}

std::wstring get_fmv_root() {
    const DWORD required = GetEnvironmentVariableW(L"PSX_FMV_HD_DIR", nullptr, 0);
    if (required > 1 && required < 32768) {
        std::wstring env(static_cast<size_t>(required), L'\0');
        const DWORD copied = GetEnvironmentVariableW(L"PSX_FMV_HD_DIR",
                                                      env.data(), required);
        if (copied && copied < required) {
            env.resize(copied);
            if (env == L"0") return {};
            return env;
        }
    }
    if (required == 1) return {};

    wchar_t module[32768]{};
    const DWORD n = GetModuleFileNameW(nullptr, module, 32768);
    if (!n || n >= 32768) return {};
    std::wstring root(module, n);
    const size_t slash = root.find_last_of(L"\\/");
    if (slash == std::wstring::npos) return {};
    root.resize(slash + 1);
    root += L"fmv_hd";
    return root;
}

void preload_movies() {
    const std::wstring root = get_fmv_root();
    if (root.empty()) return;
    std::ifstream list(std::filesystem::path(root) / L"liste.txt");
    if (!list) return;

    std::string line;
    uint32_t prepared = 0;
    uint32_t indexless_prepared = 0;
    bool first_line = true;
    while (std::getline(list, line)) {
        if (first_line && line.size() >= 3u &&
            static_cast<unsigned char>(line[0]) == 0xEFu &&
            static_cast<unsigned char>(line[1]) == 0xBBu &&
            static_cast<unsigned char>(line[2]) == 0xBFu)
            line.erase(0, 3u);
        first_line = false;
        while (!line.empty() && (line.back() == '\r' || line.back() == ' ' || line.back() == '\t'))
            line.pop_back();
        size_t first = line.find_first_not_of(" \t");
        if (first == std::string::npos) continue;
        line.erase(0, first);
        if (line.empty() || line[0] == '#' || line == "." || line == ".." ||
            line.find('/') != std::string::npos || line.find('\\') != std::string::npos ||
            line.find(':') != std::string::npos) continue;

        const std::wstring wide_name = utf8_to_wide(line.c_str());
        if (wide_name.empty()) continue;
        const std::filesystem::path directory = std::filesystem::path(root) / wide_name;
        FmvHdIndexHeader header{};
        uint32_t audio_sectors = 0;
        bool built_in_indexless = false;
        std::ifstream index_file(directory / L"index.bin", std::ios::binary);
        if (index_file) {
            index_file.read(reinterpret_cast<char *>(&header), sizeof(header));
            if (!index_file || std::memcmp(header.magic, "FMVHD003", 8) != 0 ||
                header.stream_lba_lo < 0 || header.stream_lba_hi < header.stream_lba_lo)
                continue;
            const uint64_t span = static_cast<uint64_t>(header.stream_lba_hi) -
                                  static_cast<uint64_t>(header.stream_lba_lo) + 1u;
            audio_sectors = (span % 8u == 0u && span / 8u <= kMaxAudioSectors)
                ? static_cast<uint32_t>(span / 8u) : 0u;
        } else {
            /* Built-in EsVb packs use their numeric SetLoc folder name.
             * The pinned STELLA.XA MDEC provenance map replaces index.bin. */
            char *end = nullptr;
            const long start_lba = std::strtol(line.c_str(), &end, 10);
            if (!end || end == line.c_str() || *end != '\0' ||
                start_lba <= 0 || start_lba > std::numeric_limits<int32_t>::max() ||
                !gpu_fmv_hd_get_stella_stream_info(
                    static_cast<int32_t>(start_lba), &header, &audio_sectors) ||
                audio_sectors > kMaxAudioSectors)
                continue;
            built_in_indexless = true;
        }
        const std::string dir_utf8 = wide_to_utf8(directory.wstring());
        int has_audio = 0;
        if (mf_prepare_movie(dir_utf8.c_str(), &header, audio_sectors, &has_audio)) {
            ++prepared;
            if (built_in_indexless) ++indexless_prepared;
        }
    }
    if (indexless_prepared) {
        /* Mod activation precedes memory_init(). Preserve this request there;
         * the optional capture writer remains separately gated by its env var. */
        if (psx_fmv_provenance_capture_set_enabled(1)) {
            std::fprintf(stdout,
                "psxrecomp: enabled CD/MDEC source tracking for %u indexless FMV pack(s)\n",
                indexless_prepared);
        } else {
            std::fprintf(stderr,
                "psxrecomp: failed to allocate CD/MDEC source tracking; indexless FMV disabled\n");
        }
    }
    std::fprintf(stdout, "psxrecomp: preloaded %u external FMV MP4 pack(s)\n", prepared);
}

void external_fmv_activate() {
    static const FmvHdExternalProvider provider = {
        sizeof(FmvHdExternalProvider),
        mf_prepare_movie,
        mf_decode_video_frame,
        mf_decode_audio_sector,
        mf_release_movie
    };
    if (gpu_fmv_hd_set_external_provider(&provider)) {
        preload_movies();
    } else {
        std::fprintf(stderr, "psxrecomp: external FMV provider registration failed\n");
    }
}

void external_fmv_reset() {
    /* Host-only reset may run before renderer teardown. Disable replacement
     * but keep the prepared MP4/audio cache; renderer shutdown releases readers. */
    gpu_fmv_hd_set_external_provider_enabled(0);
}

} // namespace

PSX_MOD_CONSTRUCTOR(psx_register_external_fmv_plugin) {
    (void)psx_mod_register_session_reset_plugin("esvb.external-fmv", external_fmv_reset);
    (void)psx_mod_register_activation_plugin("esvb.external-fmv", external_fmv_activate);
}

#else
/* Keep the shared package's static plugin identity resolvable on non-Windows
 * builds. No external replacement is enabled without Media Foundation. */
#include "gpu_fmv_hd.h"
#include "mod_plugins.h"

namespace {
void external_fmv_activate() {}
void external_fmv_reset() {}
}

PSX_MOD_CONSTRUCTOR(psx_register_external_fmv_plugin) {
    (void)psx_mod_register_session_reset_plugin("esvb.external-fmv", external_fmv_reset);
    (void)psx_mod_register_activation_plugin("esvb.external-fmv", external_fmv_activate);
}
#endif
