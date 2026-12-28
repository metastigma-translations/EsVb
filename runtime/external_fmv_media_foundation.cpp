#include "cpu_state.h"
#include "func_override.h"
#include "mod_plugins.h"
#include "mdec.h"
#include "psx_memory.h"

#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace {

bool stella_vlc_trace_enabled() {
    static const bool enabled = [] {
        const char *value = std::getenv("PSX_FMV_HD_TRACE");
        return value && value[0] != '\0' && value[0] != '0';
    }();
    return enabled;
}

constexpr uint32_t kStellaVlcFunction = 0x800703B4u;
constexpr uint32_t kStellaVlcInputBytes = 2016u; /* STRRBUF payload per CD sector. */
constexpr uint32_t kStellaVlcBufferBytes = 0x14000u; /* VLCBUF0 / VLCBUF1 allocation. */
constexpr uint32_t kStellaVlcMaxDmaWords = (kStellaVlcBufferBytes - 4u) / 4u;
constexpr uint32_t kStellaVlcGuard[] = {
    0x3C088007u, /* lui   $t0, 0x8007 */
    0x250809E8u, /* addiu $t0, $t0, 0x09e8 */
    0x3C068007u, /* lui   $a2, 0x8007 */
    0x24C61218u  /* addiu $a2, $a2, 0x1218 */
};

bool s_stella_vlc_override_registered = false;

void trace_stella_mdec_boundary(const char *stage, uint32_t call_number,
                                  int32_t source_lba, uint64_t source_generation,
                                  uint32_t expected_new_words) {
    if (!stella_vlc_trace_enabled()) return;

    MDECDebugState mdec_state{};
    MDECDecodeSourceRange source_range{};
    source_range.first_lba = -1;
    source_range.last_lba = -1;
    mdec_debug_get_state(&mdec_state);
    const int source_valid = mdec_get_last_color_decode_source(&source_range);
    /* count_words walks the full RAM sidecar; sample only the first two
     * hook calls to keep tracing bounded even on the hot per-sector path. */
    const bool pending_sampled = source_generation != 0u && call_number <= 2u;
    const uint32_t pending_words = pending_sampled
        ? psx_fmv_provenance_count_words(source_generation) : 0u;

    std::fprintf(stderr,
        "psxrecomp: FMV TRACE STELLA MDEC stage=%s call=%u src_lba=%d gen=%llu "
        "pending_sampled=%u pending_tag_words=%u new_words=%u all_serial=%u color_serial=%u "
        "command=%08X expected_halfwords=%u input_count=%u busy=%u "
        "stop_reason=%u decode_pos=%u decode_end=%u macroblocks=%u "
        "source_valid=%u source_lba=%d..%d source_gen=%llu source_halfwords=%u\\n",
        stage, call_number, source_lba,
        static_cast<unsigned long long>(source_generation),
        pending_sampled ? 1u : 0u, pending_words, expected_new_words,
        mdec_get_decode_count(), mdec_get_color_decode_count(),
        mdec_state.command, mdec_state.expected_halfwords, mdec_state.input_count,
        mdec_state.busy, mdec_state.decode_stop_reason,
        mdec_state.decode_input_pos, mdec_state.decode_input_end,
        mdec_state.decode_macroblocks, source_valid,
        source_range.first_lba, source_range.last_lba,
        static_cast<unsigned long long>(source_range.stream_generation),
        source_range.consumed_halfwords);
    std::fflush(stderr);
}

int stella_vlc_provenance_wrap(CPUState *cpu) {
    if (!cpu) return 0;

    static uint32_t capture_call_count = 0;
    static uint32_t passthrough_call_count = 0;
    const bool capture_enabled = psx_fmv_provenance_capture_enabled() != 0;
    const uint32_t call_number = capture_enabled
        ? ++capture_call_count : ++passthrough_call_count;
    const bool trace_call = stella_vlc_trace_enabled() &&
        call_number <= (capture_enabled ? 128u : 4u);
    const uint32_t source = cpu->gpr[4];
    const uint32_t destination = cpu->gpr[5];

    if (!capture_enabled) {
        func_override_call_original(cpu);
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC hit=%u capture=0 src=%08X dst=%08X\n",
                call_number, source, destination);
        return 1;
    }
    if (trace_call)
        std::fprintf(stderr,
            "psxrecomp: FMV TRACE STELLA VLC hit=%u src=%08X dst=%08X capture=1\n",
            call_number, source, destination);

    uint32_t source_offset = 0;
    uint32_t destination_offset = 0;
    const bool source_span_ok = source != 0u && (source & 3u) == 0u &&
        psx_ram_resolve(source, kStellaVlcInputBytes, &source_offset);
    const bool destination_span_ok = destination != 0u && (destination & 3u) == 0u &&
        psx_ram_resolve(destination, kStellaVlcBufferBytes, &destination_offset);
    const bool spans_disjoint = source_span_ok && destination_span_ok &&
        (static_cast<uint64_t>(source_offset) + kStellaVlcInputBytes <= destination_offset ||
         static_cast<uint64_t>(destination_offset) + kStellaVlcBufferBytes <= source_offset);

    func_override_call_original(cpu);

    if (!source_span_ok) {
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC reject=source-span src=%08X\n",
                source);
        return 1;
    }

    int32_t source_lba = -1;
    uint64_t source_generation = 0;
    bool have_source_tag = false;
    bool source_tags_uniform = true;
    uint32_t tagged_words = 0;
    uint32_t missing_words = 0;
    uint32_t mixed_words = 0;

    /* The transform has consumed this source block. Consume every word's tag
     * even after a mismatch so STRRBUF cannot keep an ended generation alive. */
    for (uint32_t offset = 0; offset < kStellaVlcInputBytes; offset += 4u) {
        int32_t word_lba = -1;
        uint64_t word_generation = 0;
        if (!psx_fmv_provenance_take_word(source + offset, &word_lba,
                                          &word_generation)) {
            source_tags_uniform = false;
            ++missing_words;
            continue;
        }
        ++tagged_words;
        if (!have_source_tag) {
            source_lba = word_lba;
            source_generation = word_generation;
            have_source_tag = true;
        } else if (word_lba != source_lba ||
                   word_generation != source_generation) {
            source_tags_uniform = false;
            ++mixed_words;
        }
    }

    if (!source_tags_uniform || !have_source_tag || source_lba < 0 ||
        source_generation == 0u || !destination_span_ok || !spans_disjoint) {
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC reject=source-tags tagged=%u missing=%u mixed=%u uniform=%u have=%u lba=%d gen=%llu dst_ok=%u disjoint=%u\n",
                tagged_words, missing_words, mixed_words,
                source_tags_uniform ? 1u : 0u, have_source_tag ? 1u : 0u,
                source_lba, static_cast<unsigned long long>(source_generation),
                destination_span_ok ? 1u : 0u, spans_disjoint ? 1u : 0u);
        return 1;
    }

    /* 0x800703B4 transforms the compressed STRRBUF block into a generated
     * MDEC DECODE command plus VLC payload in the selected VLCBUF. Resource-2
     * passes the command's low halfword to 0x800700A4, which builds DMA0 BCR
     * as ((count >> 5) << 16) | 0x20 and MADR as destination + 4.
     * Validate the generated opcode, then reproduce the exact BCR truncation. */
    const uint32_t mdec_command = psx_mod_read_word(destination);
    const uint32_t mdec_opcode = mdec_command >> 29u;
    if (mdec_opcode != 1u) {
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC reject=opcode command=%08X opcode=%u\n",
                mdec_command, mdec_opcode);
        return 1;
    }
    const uint32_t dma_count_halfword = mdec_command & 0xFFFFu;
    const uint32_t dma_words = (dma_count_halfword >> 5) * 32u;
    if (dma_words == 0u || dma_words > kStellaVlcMaxDmaWords) {
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC reject=bcr command=%08X count=%u dma_words=%u max=%u\n",
                mdec_command, dma_count_halfword, dma_words, kStellaVlcMaxDmaWords);
        return 1;
    }

    /* At this point raw STRRBUF tags are consumed but the current VLCBUF
     * payload has not yet been tagged. The pending count therefore measures
     * whether DMA0 drained earlier packets from this generation. */
    if (trace_call)
        trace_stella_mdec_boundary("before-current-dma0", call_number,
                                   source_lba, source_generation, dma_words);

    const uint32_t payload_address = destination + 4u; /* MDEC command is excluded from DMA0 payload */
    const uint32_t payload_bytes = dma_words * 4u;
    if (!psx_ram_resolve(payload_address, payload_bytes, nullptr)) {
        if (trace_call)
            std::fprintf(stderr,
                "psxrecomp: FMV TRACE STELLA VLC reject=payload-span addr=%08X bytes=%u\n",
                payload_address, payload_bytes);
        return 1;
    }

    for (uint32_t word = 0; word < dma_words; ++word) {
        psx_fmv_provenance_mark_cdrom_word(
            payload_address + word * 4u, source_lba, source_generation);
    }
    if (trace_call)
        trace_stella_mdec_boundary("after-current-mark", call_number,
                                   source_lba, source_generation, dma_words);
    if (trace_call)
        std::fprintf(stderr,
            "psxrecomp: FMV TRACE STELLA VLC propagated src=%08X dst=%08X command=%08X count=%u words=%u lba=%d gen=%llu\n",
            source, destination, mdec_command, dma_count_halfword, dma_words,
            source_lba, static_cast<unsigned long long>(source_generation));
    return 1;
}

void register_stella_vlc_provenance_wrap() {
    s_stella_vlc_override_registered =
        psx_mod_register_function_override(
            "esvb.external-fmv:stella-vlc", kStellaVlcFunction,
            stella_vlc_provenance_wrap, kStellaVlcGuard,
            static_cast<int>(sizeof(kStellaVlcGuard) / sizeof(kStellaVlcGuard[0])),
            FO_CREDIT_SELF) != 0;
    if (!s_stella_vlc_override_registered) {
        std::fputs("psxrecomp: guarded STELLA VLC provenance hook registration failed\n",
                   stderr);
    } else if (stella_vlc_trace_enabled()) {
        std::fputs("psxrecomp: FMV TRACE STELLA VLC provenance hook registered at 0x800703B4\n",
                   stderr);
    }
}

} // namespace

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

#include <algorithm>
#include <cstdint>
#include <cstdarg>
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

bool fmv_trace_enabled() {
    static const bool enabled = [] {
        char value[8]{};
        const DWORD length = GetEnvironmentVariableA("PSX_FMV_HD_TRACE", value,
                                                       static_cast<DWORD>(sizeof(value)));
        return length != 0 && value[0] != '0';
    }();
    return enabled;
}

void fmv_trace(const char *format, ...) {
    if (!fmv_trace_enabled()) return;
    std::fputs("psxrecomp: FMV TRACE ", stderr);
    va_list args;
    va_start(args, format);
    std::vfprintf(stderr, format, args);
    va_end(args);
    std::fputc('\n', stderr);
    std::fflush(stderr);
}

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
    LONGLONG video_duration_100ns = 0;
    LONGLONG video_first_sample_pts_100ns = 0;
    LONGLONG video_frame_step_100ns = 0;
    uint32_t expected_video_frames = 0;
    std::vector<int16_t> audio;
    bool audio_ready = false;
    bool video_failure_logged = false;
    uint32_t video_request_count = 0;
    uint32_t video_success_count = 0;
    /* Serializes requests and the Source Reader's seek/read PTS cursor. */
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

bool get_presentation_duration(IMFSourceReader *reader, LONGLONG *duration_100ns) {
    if (!reader || !duration_100ns) return false;
    *duration_100ns = 0;
    PROPVARIANT duration;
    PropVariantInit(&duration);
    const HRESULT hr = reader->GetPresentationAttribute(
        MF_SOURCE_READER_MEDIASOURCE, MF_PD_DURATION, &duration);
    if (SUCCEEDED(hr)) {
        if (duration.vt == VT_UI8 &&
            duration.uhVal.QuadPart <=
                static_cast<ULONGLONG>(std::numeric_limits<LONGLONG>::max())) {
            *duration_100ns = static_cast<LONGLONG>(duration.uhVal.QuadPart);
        } else if (duration.vt == VT_I8 && duration.hVal.QuadPart >= 0) {
            *duration_100ns = duration.hVal.QuadPart;
        }
    }
    PropVariantClear(&duration);
    return SUCCEEDED(hr) && *duration_100ns > 0;
}

HRESULT open_video_reader(MovieState &state) {
    if (state.video_reader) {
        state.video_reader->Release();
        state.video_reader = nullptr;
    }
    state.video_pts_valid = false;
    HRESULT hr = create_source_reader(state.path, true, &state.video_reader);
    if (SUCCEEDED(hr) && state.video_reader)
        hr = select_video_rgb32(state.video_reader, &state.width,
                                &state.height, &state.stride);
    if (FAILED(hr) || !state.video_reader) {
        if (state.video_reader) {
            state.video_reader->Release();
            state.video_reader = nullptr;
        }
        return FAILED(hr) ? hr : E_FAIL;
    }
    return S_OK;
}

HRESULT probe_video(const std::wstring &path, int *width, int *height, LONG *stride,
                    LONGLONG *duration_100ns, LONGLONG *first_sample_pts_100ns) {
    if (duration_100ns) *duration_100ns = 0;
    if (first_sample_pts_100ns) *first_sample_pts_100ns = 0;
    IMFSourceReader *reader = nullptr;
    HRESULT hr = create_source_reader(path, true, &reader);
    if (SUCCEEDED(hr)) hr = select_video_rgb32(reader, width, height, stride);
    if (SUCCEEDED(hr)) {
        LONGLONG duration = 0;
        if (get_presentation_duration(reader, &duration) && duration_100ns)
            *duration_100ns = duration;
        if (first_sample_pts_100ns) {
            DWORD actual_stream = 0, flags = 0;
            LONGLONG first_pts = 0;
            IMFSample *sample = nullptr;
            const HRESULT first_hr = reader->ReadSample(
                MF_SOURCE_READER_FIRST_VIDEO_STREAM, 0,
                &actual_stream, &flags, &first_pts, &sample);
            if (SUCCEEDED(first_hr) && sample && first_pts >= 0)
                *first_sample_pts_100ns = first_pts;
            if (sample) sample->Release();
        }
    }
    if (reader) reader->Release();
    return hr;
}

struct AudioDecodeDiagnostics {
    const char *stage = "not-run";
    HRESULT hr = E_FAIL;
    size_t decoded_frames = 0;
    size_t expected_frames = 0;
    uint32_t read_iterations = 0;
    bool end_of_stream = false;
    LONGLONG source_duration_100ns = 0;
    LONGLONG expected_duration_100ns = 0;
};

bool decode_audio_track(const std::wstring &path, uint32_t sectors,
                        std::vector<int16_t> *pcm,
                        AudioDecodeDiagnostics *diagnostics) {
    if (diagnostics) *diagnostics = {};
    if (!pcm || !sectors || sectors > kMaxAudioSectors) {
        if (diagnostics) {
            diagnostics->stage = "validate-arguments";
            diagnostics->hr = E_INVALIDARG;
        }
        return false;
    }
    const uint64_t expected_frames64 =
        static_cast<uint64_t>(sectors) * kAudioFramesPerXaSector;
    if (expected_frames64 > std::numeric_limits<size_t>::max() / 2u) {
        if (diagnostics) {
            diagnostics->stage = "expected-sample-count-overflow";
            diagnostics->hr = HRESULT_FROM_WIN32(ERROR_ARITHMETIC_OVERFLOW);
        }
        return false;
    }
    const size_t expected_samples = static_cast<size_t>(expected_frames64) * 2u;
    std::vector<int16_t> decoded;
    uint32_t read_iterations = 0;
    bool end_of_stream = false;
    const char *failure_stage = "open-source-reader";
    const uint64_t expected_duration_100ns =
        (expected_frames64 * 10000000ull) / 44100ull;
    LONGLONG source_duration_100ns = 0;

    auto record_failure = [&](const char *stage, HRESULT failure_hr) {
        if (diagnostics) {
            diagnostics->stage = stage;
            diagnostics->hr = failure_hr;
            diagnostics->decoded_frames = decoded.size() / 2u;
            diagnostics->expected_frames = static_cast<size_t>(expected_frames64);
            diagnostics->read_iterations = read_iterations;
            diagnostics->end_of_stream = end_of_stream;
            diagnostics->source_duration_100ns = source_duration_100ns;
            diagnostics->expected_duration_100ns =
                static_cast<LONGLONG>(expected_duration_100ns);
        }
    };

    IMFSourceReader *reader = nullptr;
    HRESULT hr = create_source_reader(path, false, &reader);
    if (FAILED(hr) || !reader) {
        if (reader) reader->Release();
        record_failure("open-source-reader", FAILED(hr) ? hr : E_POINTER);
        return false;
    }

    failure_stage = "select-audio-stream";
    hr = reader->SetStreamSelection(MF_SOURCE_READER_ALL_STREAMS, FALSE);
    if (SUCCEEDED(hr))
        hr = reader->SetStreamSelection(MF_SOURCE_READER_FIRST_AUDIO_STREAM, TRUE);
    if (FAILED(hr)) {
        reader->Release();
        record_failure(failure_stage, hr);
        return false;
    }

    failure_stage = "probe-audio-duration";
    const bool have_source_duration =
        get_presentation_duration(reader, &source_duration_100ns);
    const uint64_t one_xa_sector_100ns =
        (static_cast<uint64_t>(kAudioFramesPerXaSector) * 10000000ull) / 44100ull;
    if (have_source_duration &&
        static_cast<uint64_t>(source_duration_100ns) + one_xa_sector_100ns <
            expected_duration_100ns) {
        reader->Release();
        record_failure("short-presentation-duration", MF_E_END_OF_STREAM);
        return false;
    }

    failure_stage = "configure-pcm-output";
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
    if (FAILED(hr)) {
        reader->Release();
        record_failure(failure_stage, hr);
        return false;
    }

    decoded.reserve(expected_samples);
    for (; read_iterations < 100000u;) {
        ++read_iterations;
        DWORD actual_stream = 0, flags = 0;
        LONGLONG timestamp = 0;
        IMFSample *sample = nullptr;
        failure_stage = "ReadSample";
        hr = reader->ReadSample(MF_SOURCE_READER_FIRST_AUDIO_STREAM, 0,
                                &actual_stream, &flags, &timestamp, &sample);
        if (FAILED(hr)) {
            if (sample) sample->Release();
            break;
        }
        if (sample) {
            IMFMediaBuffer *buffer = nullptr;
            failure_stage = "ConvertToContiguousBuffer";
            HRESULT sample_hr = sample->ConvertToContiguousBuffer(&buffer);
            if (SUCCEEDED(sample_hr)) {
                BYTE *bytes = nullptr;
                DWORD maximum = 0, current = 0;
                failure_stage = "IMFMediaBuffer-Lock";
                sample_hr = buffer->Lock(&bytes, &maximum, &current);
                if (SUCCEEDED(sample_hr)) {
                    if ((current % 4u) != 0u) {
                        failure_stage = "pcm-block-alignment";
                        sample_hr = MF_E_INVALIDMEDIATYPE;
                    } else {
                        const size_t samples = static_cast<size_t>(current / 2u);
                        if (decoded.size() > expected_samples + 4704u * 2u ||
                            samples > expected_samples + 4704u * 2u - decoded.size()) {
                            failure_stage = "pcm-sample-count-overflow";
                            sample_hr = MF_E_INVALIDMEDIATYPE;
                        } else {
                            const int16_t *begin = reinterpret_cast<const int16_t *>(bytes);
                            decoded.insert(decoded.end(), begin, begin + samples);
                        }
                    }
                    buffer->Unlock();
                }
                buffer->Release();
            }
            sample->Release();
            if (FAILED(sample_hr)) {
                hr = sample_hr;
                break;
            }
        }
        /* Some Source Readers return the final valid sample together with
         * END_OF_STREAM. Account for it before terminating the loop. */
        if (flags & MF_SOURCE_READERF_ENDOFSTREAM) {
            hr = S_OK;
            end_of_stream = true;
            break;
        }
    }

    reader->Release();
    if (FAILED(hr)) {
        record_failure(failure_stage, hr);
        return false;
    }
    if (decoded.size() < expected_samples) {
        record_failure(end_of_stream ? "short-at-end-of-stream" :
                       "short-before-end-of-stream", hr);
        return false;
    }
    decoded.resize(expected_samples); /* Ignore encoder padding beyond the disc span. */
    *pcm = std::move(decoded);
    if (diagnostics) {
        diagnostics->stage = "ok";
        diagnostics->hr = S_OK;
        diagnostics->decoded_frames = static_cast<size_t>(expected_frames64);
        diagnostics->expected_frames = static_cast<size_t>(expected_frames64);
        diagnostics->read_iterations = read_iterations;
        diagnostics->end_of_stream = end_of_stream;
    }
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
    if (!movie_dir || !index || std::memcmp(index->magic, "FMVHD003", 8) != 0) {
        fmv_trace("prepare rejected: invalid arguments or index header for '%s'",
                  movie_dir ? movie_dir : "(null)");
        return 0;
    }
    const std::string key = normalize_key(movie_dir);
    if (key.empty()) {
        fmv_trace("prepare rejected: empty normalized pack path");
        return 0;
    }
    if (auto existing = find_movie(movie_dir)) {
        if (has_audio) *has_audio = existing->audio_ready ? 1 : 0;
        fmv_trace("pack already prepared: %s", movie_dir);
        return 1;
    }

    ComApartment com;
    if (!com.ok()) {
        fmv_trace("prepare rejected: COM MTA initialization failed for %s", movie_dir);
        return 0;
    }
    ensure_mf_started();
    if (FAILED(g_mf_startup)) {
        fmv_trace("prepare rejected: MFStartup failed (HRESULT=0x%08lX) for %s",
                  static_cast<unsigned long>(g_mf_startup), movie_dir);
        return 0;
    }

    auto state = std::make_shared<MovieState>();
    state->path = utf8_to_wide(movie_dir);
    if (state->path.empty()) {
        fmv_trace("prepare rejected: pack path is not valid UTF-8: %s", movie_dir);
        return 0;
    }
    state->path += L"\\movie.mp4";
    const DWORD attributes = GetFileAttributesW(state->path.c_str());
    if (attributes == INVALID_FILE_ATTRIBUTES) {
        fmv_trace("prepare rejected: movie.mp4 missing/unreadable in %s (GetLastError=%lu)",
                  movie_dir, static_cast<unsigned long>(GetLastError()));
        return 0;
    }

    const HRESULT probe_hr = probe_video(state->path, &state->width, &state->height,
                                         &state->stride, &state->video_duration_100ns,
                                         &state->video_first_sample_pts_100ns);
    if (FAILED(probe_hr)) {
        fmv_trace("prepare rejected: Media Foundation cannot open/select H.264 RGB32 video in %s (HRESULT=0x%08lX)",
                  movie_dir, static_cast<unsigned long>(probe_hr));
        return 0;
    }

    state->expected_video_frames = index->frames;
    if (state->expected_video_frames &&
        state->video_duration_100ns > state->video_first_sample_pts_100ns) {
        state->video_frame_step_100ns =
            (state->video_duration_100ns - state->video_first_sample_pts_100ns) /
            static_cast<LONGLONG>(state->expected_video_frames);
    }

    uint64_t guest_fps_num = index->fps_num ? index->fps_num : 15u;
    const uint64_t guest_sub = index->sub ? index->sub : 1u;
    guest_fps_num *= guest_sub;
    const uint64_t guest_fps_den = index->fps_den ? index->fps_den : 1u;
    uint64_t expected_video_duration_100ns = 0;
    if (index->frames && guest_fps_num) {
        const uint64_t frame_ticks = static_cast<uint64_t>(index->frames) * 10000000ull;
        if (frame_ticks <= std::numeric_limits<uint64_t>::max() / guest_fps_den)
            expected_video_duration_100ns = (frame_ticks * guest_fps_den) / guest_fps_num;
    }
    fmv_trace("video timing pack=%s frames=%u guest_fps=%llu/%llu "
              "guest_display_ms=%llu mp4_duration_ms=%llu mp4_first_sample_ms=%llu "
              "mp4_source_frame_step_ms=%llu",
              movie_dir, index->frames,
              static_cast<unsigned long long>(guest_fps_num),
              static_cast<unsigned long long>(guest_fps_den),
              static_cast<unsigned long long>(expected_video_duration_100ns / 10000ull),
              static_cast<unsigned long long>(state->video_duration_100ns / 10000ull),
              static_cast<unsigned long long>(state->video_first_sample_pts_100ns / 10000ull),
              static_cast<unsigned long long>(state->video_frame_step_100ns / 10000ull));

    state->expected_audio_sectors = audio_sectors;
    if (audio_sectors) {
        AudioDecodeDiagnostics audio_diagnostics{};
        state->audio_ready = decode_audio_track(state->path, audio_sectors,
                                                 &state->audio, &audio_diagnostics);
        if (!state->audio_ready) {
            fmv_trace("AAC unavailable in %s for %u XA sectors; stage=%s HRESULT=0x%08lX "
                      "decoded_frames=%llu expected_frames=%llu read_iterations=%u eos=%u "
                      "source_duration_ms=%llu expected_duration_ms=%llu; "
                      "native XA audio will be used",
                      movie_dir, audio_sectors, audio_diagnostics.stage,
                      static_cast<unsigned long>(audio_diagnostics.hr),
                      static_cast<unsigned long long>(audio_diagnostics.decoded_frames),
                      static_cast<unsigned long long>(audio_diagnostics.expected_frames),
                      audio_diagnostics.read_iterations,
                      audio_diagnostics.end_of_stream ? 1u : 0u,
                      static_cast<unsigned long long>(audio_diagnostics.source_duration_100ns / 10000ull),
                      static_cast<unsigned long long>(audio_diagnostics.expected_duration_100ns / 10000ull));
        }
    }

    {
        std::lock_guard<std::mutex> guard(g_movies_mutex);
        const auto inserted = g_movies.emplace(key, state);
        if (!inserted.second) state = inserted.first->second;
    }
    if (has_audio) *has_audio = state->audio_ready ? 1 : 0;
    std::fprintf(stdout, "psxrecomp: external FMV prepared %s (video%s)\n",
                 movie_dir, state->audio_ready ? ", AAC audio" : ", native XA audio");
    fmv_trace("pack ready: %s, %dx%d RGB32, %u audio sectors, AAC=%s",
              movie_dir, state->width, state->height, audio_sectors,
              state->audio_ready ? "ready" : "native XA");
    return 1;
}

int mf_decode_video_frame(const char *movie_dir, uint32_t frame,
                          uint32_t fps_num, uint32_t fps_den,
                          uint8_t **rgba, int *width, int *height) {
    if (rgba) *rgba = nullptr;
    if (width) *width = 0;
    if (height) *height = 0;
    if (!rgba || !width || !height || !fps_num || !fps_den) {
        fmv_trace("frame decode rejected: invalid arguments (dir=%s frame=%u fps=%u/%u)",
                  movie_dir ? movie_dir : "(null)", frame, fps_num, fps_den);
        return 0;
    }
    auto state = find_movie(movie_dir);
    if (!state) {
        fmv_trace("frame decode rejected: pack was not preloaded (%s)",
                  movie_dir ? movie_dir : "(null)");
        return 0;
    }
    std::lock_guard<std::mutex> video_guard(state->video_mutex);
    const uint32_t request_ordinal = ++state->video_request_count;

    uint64_t target64 = 0;
    bool source_ordinal_mapping = false;
    auto fail = [&](const char *reason, HRESULT hr) {
        if (!state->video_failure_logged) {
            fmv_trace("video decode failed request=%u for %s frame=%u "
                      "target_ms=%llu mp4_duration_ms=%llu last_sample_ms=%llu "
                      "mapping=%s: %s (HRESULT=0x%08lX)",
                      request_ordinal, movie_dir, frame,
                      static_cast<unsigned long long>(target64 / 10000ull),
                      static_cast<unsigned long long>(state->video_duration_100ns / 10000ull),
                      static_cast<unsigned long long>(state->last_video_pts_100ns / 10000ull),
                      source_ordinal_mapping ? "source-ordinal" : "guest-rate-fallback",
                      reason, static_cast<unsigned long>(hr));
            state->video_failure_logged = true;
        }
        return 0;
    };

    if (state->expected_video_frames &&
        state->video_duration_100ns > state->video_first_sample_pts_100ns) {
        if (frame >= state->expected_video_frames)
            return fail("requested frame ordinal is outside the prepared MP4 frame count",
                        E_INVALIDARG);
        /* Index FPS is guest presentation cadence, not MP4 decode cadence.
         * Each MDEC ordinal maps to one MP4 frame; use the MP4 source timeline. */
        const uint64_t first_pts =
            static_cast<uint64_t>(state->video_first_sample_pts_100ns);
        const uint64_t source_span = static_cast<uint64_t>(
            state->video_duration_100ns - state->video_first_sample_pts_100ns);
        const uint64_t frame_count = state->expected_video_frames;
        const uint64_t quotient = source_span / frame_count;
        const uint64_t remainder = source_span % frame_count;
        const uint64_t offset =
            static_cast<uint64_t>(frame) * quotient +
            (static_cast<uint64_t>(frame) * remainder) / frame_count;
        if (first_pts > std::numeric_limits<uint64_t>::max() - offset)
            return fail("source-frame presentation timestamp overflow", E_INVALIDARG);
        target64 = first_pts + offset;
        source_ordinal_mapping = true;
    } else {
        /* Retain the generic-index path if source duration/frame count is
         * unavailable. Built-in indexless STELLA always uses source ordinals. */
        const uint64_t frame_ticks = static_cast<uint64_t>(frame) * 10000000ull;
        if (frame_ticks > std::numeric_limits<uint64_t>::max() / fps_den)
            return fail("target presentation timestamp overflow", E_INVALIDARG);
        target64 = (frame_ticks * fps_den) / fps_num;
    }
    if (target64 > static_cast<uint64_t>(std::numeric_limits<LONGLONG>::max()))
        return fail("target presentation timestamp overflow", E_INVALIDARG);
    const LONGLONG target_pts = static_cast<LONGLONG>(target64);

    ComApartment com;
    if (!com.ok()) return fail("COM MTA initialization failed", E_FAIL);

    const bool opened_fresh = state->video_reader == nullptr;
    if (opened_fresh) {
        const HRESULT open_hr = open_video_reader(*state);
        if (FAILED(open_hr))
            return fail("opening MP4 or selecting H.264 RGB32 stream", open_hr);
        fmv_trace("video reader opened for %s (%dx%d RGB32) first_sample_pts=%lld "
                  "source_duration=%lld source_frames=%u",
                  movie_dir, state->width, state->height,
                  static_cast<long long>(state->video_first_sample_pts_100ns),
                  static_cast<long long>(state->video_duration_100ns),
                  state->expected_video_frames);
    }

    /* Decode look-ahead sequentially. For a backwards request or a large jump,
     * flush queued samples before repositioning the synchronous Source Reader. */
    constexpr LONGLONG kMaxSequentialGap100ns = 2ll * 10000000ll;
    const bool need_seek = !opened_fresh &&
        (!state->video_pts_valid ||
         target_pts <= state->last_video_pts_100ns ||
         target_pts - state->last_video_pts_100ns > kMaxSequentialGap100ns);
    HRESULT hr = S_OK;
    if (need_seek) {
        hr = state->video_reader->Flush(MF_SOURCE_READER_FIRST_VIDEO_STREAM);
        if (SUCCEEDED(hr)) {
            PROPVARIANT position;
            PropVariantInit(&position);
            position.vt = VT_I8;
            position.hVal.QuadPart = target_pts;
            hr = state->video_reader->SetCurrentPosition(GUID_NULL, position);
            PropVariantClear(&position);
        }
        if (FAILED(hr)) {
            state->video_pts_valid = false;
            return fail("flushing or seeking MP4 to requested presentation timestamp", hr);
        }
        state->video_pts_valid = false;
    }

    LONGLONG frame_step = state->video_frame_step_100ns;
    if (frame_step <= 0)
        frame_step = static_cast<LONGLONG>(
            (10000000ull * static_cast<uint64_t>(fps_den)) / fps_num);
    if (frame_step <= 0) frame_step = 666667ll;
    const LONGLONG max_sample_lateness =
        std::max<LONGLONG>(2ll * frame_step, 1000000ll);

    IMFSample *selected = nullptr;
    bool seek_overshoot = false;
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
            if (sample_time - target_pts > max_sample_lateness) {
                sample->Release();
                state->video_pts_valid = false;
                seek_overshoot = true;
                break;
            }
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

    bool sequential_recovery = false;
    if (!selected && seek_overshoot) {
        /* Do not accept a seek result many seconds after the requested frame.
         * Reopen at the start and walk sequentially to the requested timestamp. */
        hr = open_video_reader(*state);
        if (FAILED(hr))
            return fail("reopening MP4 after an inaccurate seek", hr);
        sequential_recovery = true;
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
                if (sample_time - target_pts <= max_sample_lateness) {
                    selected = sample;
                    state->last_video_pts_100ns = sample_time;
                    state->video_pts_valid = true;
                    break;
                }
                sample->Release();
                state->video_pts_valid = false;
                break;
            }
            if (sample) sample->Release();
            if (flags & MF_SOURCE_READERF_ENDOFSTREAM) {
                state->video_pts_valid = false;
                break;
            }
        }
        fmv_trace("video seek recovery request=%u frame=%u target_pts=%lld recovered=%u",
                  request_ordinal, frame, static_cast<long long>(target_pts),
                  selected ? 1u : 0u);
    }

    if (!selected)
        return fail("no decoded sample close to the requested timestamp before end-of-stream/read limit",
                    FAILED(hr) ? hr : MF_E_END_OF_STREAM);

    IMFMediaBuffer *buffer = nullptr;
    hr = selected->ConvertToContiguousBuffer(&buffer);
    selected->Release();
    if (FAILED(hr) || !buffer) {
        if (buffer) buffer->Release();
        return fail("converting decoded sample to a contiguous RGB32 buffer",
                    FAILED(hr) ? hr : E_FAIL);
    }

    BYTE *source = nullptr;
    DWORD maximum = 0, current = 0;
    hr = buffer->Lock(&source, &maximum, &current);
    if (FAILED(hr)) {
        buffer->Release();
        return fail("locking decoded RGB32 buffer", hr);
    }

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
    if (!output)
        return fail("decoded RGB32 buffer had invalid dimensions/stride/size or allocation failed",
                    MF_E_INVALIDMEDIATYPE);
    *rgba = output;
    *width = state->width;
    *height = state->height;
    const uint32_t success_ordinal = ++state->video_success_count;
    if (success_ordinal <= 128u) {
        fmv_trace("video frame decoded request=%u success=%u frame=%u size=%dx%d "
                  "target_pts=%lld sample_pts=%lld delta_pts=%lld seek=%u recovery=%u mapping=%s",
                  request_ordinal, success_ordinal, frame, state->width, state->height,
                  static_cast<long long>(target_pts),
                  static_cast<long long>(state->last_video_pts_100ns),
                  static_cast<long long>(state->last_video_pts_100ns - target_pts),
                  need_seek ? 1u : 0u, sequential_recovery ? 1u : 0u,
                  source_ordinal_mapping ? "source-ordinal" : "guest-rate-fallback");
    }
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
    if (root.empty()) {
        fmv_trace("preload skipped: PSX_FMV_HD_DIR is empty/disabled or executable path could not be resolved");
        return;
    }
    fmv_trace("preload root: %s", wide_to_utf8(root).c_str());
    const std::filesystem::path list_path = std::filesystem::path(root) / L"liste.txt";
    std::ifstream list(list_path);
    if (!list) {
        fmv_trace("preload skipped: cannot open liste.txt at %s (GetLastError=%lu)",
                  wide_to_utf8(list_path.wstring()).c_str(), static_cast<unsigned long>(GetLastError()));
        return;
    }
    fmv_trace("opened pack list: %s", wide_to_utf8(list_path.wstring()).c_str());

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
            line.find(':') != std::string::npos) {
            fmv_trace("skip invalid pack-list entry: '%s'", line.c_str());
            continue;
        }

        const std::wstring wide_name = utf8_to_wide(line.c_str());
        if (wide_name.empty()) {
            fmv_trace("skip non-UTF8 pack-list entry");
            continue;
        }
        const std::filesystem::path directory = std::filesystem::path(root) / wide_name;
        FmvHdIndexHeader header{};
        uint32_t audio_sectors = 0;
        bool built_in_indexless = false;
        std::ifstream index_file(directory / L"index.bin", std::ios::binary);
        if (index_file) {
            index_file.read(reinterpret_cast<char *>(&header), sizeof(header));
            if (!index_file || std::memcmp(header.magic, "FMVHD003", 8) != 0 ||
                header.stream_lba_lo < 0 || header.stream_lba_hi < header.stream_lba_lo) {
                fmv_trace("skip malformed FMVHD003 index in %s", line.c_str());
                continue;
            }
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
                start_lba <= 0 || start_lba > std::numeric_limits<int32_t>::max()) {
                fmv_trace("skip unsupported/non-numeric pack folder: %s", line.c_str());
                continue;
            }
            if (!gpu_fmv_hd_get_stella_stream_info(
                    static_cast<int32_t>(start_lba), &header, &audio_sectors) ||
                audio_sectors > kMaxAudioSectors) {
                fmv_trace("skip unsupported built-in SetLoc folder: %s", line.c_str());
                continue;
            }
            built_in_indexless = true;
        }
        const std::string dir_utf8 = wide_to_utf8(directory.wstring());
        int has_audio = 0;
        fmv_trace("trying pack '%s' (%s)", line.c_str(),
                  built_in_indexless ? "built-in indexless STELLA" : "FMVHD003 index");
        if (mf_prepare_movie(dir_utf8.c_str(), &header, audio_sectors, &has_audio)) {
            ++prepared;
            if (built_in_indexless) ++indexless_prepared;
        } else {
            fmv_trace("pack preparation rejected: %s", dir_utf8.c_str());
        }
    }
    if (indexless_prepared) {
        /* The guest VLC wrapper must be registered before the game starts;
         * otherwise the GPU remains fail-closed on untagged VLCBUF input. */
        if (!s_stella_vlc_override_registered) {
            std::fprintf(stderr,
                "psxrecomp: indexless FMV disabled: STELLA VLC provenance hook is unavailable\n");
        } else if (psx_fmv_provenance_capture_set_enabled(1)) {
            std::fprintf(stdout,
                "psxrecomp: enabled CD/MDEC source tracking for %u indexless FMV pack(s)\n",
                indexless_prepared);
        } else {
            std::fprintf(stderr,
                "psxrecomp: failed to allocate CD/MDEC source tracking; indexless FMV disabled\n");
        }
    }
    std::fprintf(stdout, "psxrecomp: preloaded %u external FMV MP4 pack(s)\n", prepared);
    fmv_trace("preload summary: prepared=%u built_in_indexless=%u", prepared,
              indexless_prepared);
}

void external_fmv_activate() {
    static const FmvHdExternalProvider provider = {
        sizeof(FmvHdExternalProvider),
        mf_prepare_movie,
        mf_decode_video_frame,
        mf_decode_audio_sector,
        mf_release_movie
    };
    fmv_trace("activating external FMV provider");
    if (gpu_fmv_hd_set_external_provider(&provider)) {
        fmv_trace("external FMV provider registered");
        preload_movies();
    } else {
        std::fprintf(stderr, "psxrecomp: external FMV provider registration failed\n");
        fmv_trace("external FMV provider registration failed");
    }
}

void external_fmv_reset() {
    /* Host-only reset may run before renderer teardown. Disable replacement
     * but keep the prepared MP4/audio cache; renderer shutdown releases readers. */
    gpu_fmv_hd_set_external_provider_enabled(0);
}

} // namespace

PSX_MOD_CONSTRUCTOR(psx_register_external_fmv_plugin) {
    register_stella_vlc_provenance_wrap();
    (void)psx_mod_register_session_reset_plugin("esvb.external-fmv", external_fmv_reset);
    (void)psx_mod_register_activation_plugin("esvb.external-fmv", external_fmv_activate);
}

#else
/* Keep the shared package's static plugin identity resolvable on non-Windows
 * builds. No external replacement is enabled without Media Foundation. */
#include "gpu_fmv_hd.h"

namespace {
void external_fmv_activate() {}
void external_fmv_reset() {}
}

PSX_MOD_CONSTRUCTOR(psx_register_external_fmv_plugin) {
    register_stella_vlc_provenance_wrap();
    (void)psx_mod_register_session_reset_plugin("esvb.external-fmv", external_fmv_reset);
    (void)psx_mod_register_activation_plugin("esvb.external-fmv", external_fmv_activate);
}
#endif
