diff --git a/runtime/include/gpu_fmv_hd.h b/runtime/include/gpu_fmv_hd.h
--- a/runtime/include/gpu_fmv_hd.h
+++ b/runtime/include/gpu_fmv_hd.h
@@ -73,6 +73,44 @@
  * use gl_renderer_fmv_hd_debug_json to synchronize with rendering. */
 int gpu_fmv_hd_debug_json(char *out, size_t cap);
 
+/* Optional native MP4 provider. The existing MDEC signature/LBA matcher remains
+ * authoritative; the provider only returns decoded pixels and the exact AAC
+ * PCM slice corresponding to one delivered XA audio sector. */
+typedef struct FmvHdExternalProvider {
+    uint32_t struct_size;
+    int (*prepare_movie)(const char *movie_dir, const FmvHdIndexHeader *index,
+                         uint32_t audio_sector_count, int *has_audio);
+    int (*decode_video_frame)(const char *movie_dir, uint32_t frame,
+                              uint32_t fps_num, uint32_t fps_den,
+                              uint8_t **rgba, int *width, int *height);
+    int (*decode_audio_sector)(const char *movie_dir, uint32_t audio_sector,
+                               int16_t *stereo_44100, uint32_t frames);
+    void (*release_movie)(const char *movie_dir);
+} FmvHdExternalProvider;
+
+/* Register before the first FMV lookup, or re-register the same provider on a
+ * later session. Provider ownership is external; shutdown releases each pack. */
+int gpu_fmv_hd_set_external_provider(const FmvHdExternalProvider *provider);
+void gpu_fmv_hd_set_external_provider_enabled(int enabled);
+void gpu_fmv_hd_preload(void);
+int gpu_fmv_hd_decode_external_audio_sector(int lba, uint8_t file,
+    uint8_t channel, uint8_t coding, int16_t *stereo_44100, uint32_t frames);
+
+/* Opt-in native-scanout recorder. Set PSX_FMV_HD_CAPTURE_DIR to an existing
+ * directory. The index is written only after the exact CD stream end boundary. */
+typedef struct FmvHdCaptureSource {
+    uint64_t epoch;
+    uint64_t stream_generation;
+    int32_t stream_lba, delivered_lba, first_lba, last_lba;
+    uint32_t decode_serial, consumed_halfwords;
+    uint8_t source_valid;
+} FmvHdCaptureSource;
+void gpu_fmv_hd_capture_native_frame(const uint32_t *bgra, int src_w, int src_h,
+                                     const FmvHdCaptureSource *source);
+void gpu_fmv_hd_capture_note_eof(uint64_t stream_generation, int32_t end_lba);
+void gpu_fmv_hd_capture_stream_end(uint64_t stream_generation);
+void gpu_fmv_hd_capture_abort(void);
+
 #ifdef __cplusplus
 }
 #endif
diff --git a/runtime/src/gpu_fmv_hd.c b/runtime/src/gpu_fmv_hd.c
--- a/runtime/src/gpu_fmv_hd.c
+++ b/runtime/src/gpu_fmv_hd.c
@@ -46,6 +46,9 @@
     int32_t *frame_lbas;        /* FMVHD003: guest sector interval per frame */
     int dy;                     /* learnt vertical offset (native lines) */
     int bound_stream;
+    int external_video;
+    int external_audio;
+    uint32_t audio_sectors;
 } Movie;
 
 typedef struct Slot {
@@ -78,7 +81,34 @@
 static int s_shown_w = 0, s_shown_h = 0;
 static int s_shown_movie = -1, s_shown_frame = -1;
 static uint64_t s_shown_serial = 0;
+static FmvHdExternalProvider s_external_provider;
+static int s_external_provider_enabled = 0;
 
+
+#define FMV_CAPTURE_SIG_W 64
+#define FMV_CAPTURE_SIG_H 64
+#define FMV_CAPTURE_MAX_FRAMES 4096u
+#define FMV_CAPTURE_SIG_BYTES (FMV_CAPTURE_SIG_W * FMV_CAPTURE_SIG_H)
+typedef struct FmvHdCaptureFrame {
+    uint8_t signature[FMV_CAPTURE_SIG_BYTES];
+    int32_t first_lba, last_lba;
+    uint32_t decode_serial;
+} FmvHdCaptureFrame;
+static struct {
+    int state; /* 0 idle, 1 recording, 2 failed, 3 waiting for first valid frame */
+    char directory[768];
+    uint64_t epoch, stream_generation;
+    int32_t stream_lba, last_frame_lba, last_consumed_lba;
+    uint32_t last_decode_serial;
+    int width, height, end_seen;
+    int32_t end_lba;
+    FmvHdCaptureFrame *frames;
+    size_t count, capacity;
+} s_capture;
+static int s_capture_pending_eof;
+static uint64_t s_capture_pending_generation;
+static int32_t s_capture_pending_end_lba;
+
 static void reset_tracking(void) {
     s_cur_movie = s_cur_src = s_shown_movie = s_shown_frame = -1;
     s_cur_since = 0;
@@ -121,17 +151,29 @@
         }
         job->state = 4;                    /* in progress */
         const int movie = job->movie, frame = job->frame;
+        /* Snapshot data under the queue lock. Provider re-registration may
+         * happen when the active Mods plan changes; workers never race it. */
+        const Movie movie_info = s_movies[movie];
+        const FmvHdExternalProvider provider = s_external_provider;
+        const int provider_enabled = s_external_provider_enabled;
         SDL_UnlockMutex(s_mutex);
 
         char path[1100];
-        frame_path(&s_movies[movie], frame, path, sizeof path);
         uint8_t *file = NULL; size_t len = 0;
         int w = 0, h = 0, n = 0;
         uint8_t *rgba = NULL;
         size_t reserved = 0;
-        if (read_file(path, &file, &len)) {
-            if (stbi_info_from_memory(file, (int)len, &w, &h, &n) &&
-                w > 0 && h > 0 && w <= 8192 && h <= 8192 &&
+
+        /* Prefer decoded MP4, retaining JPEG/PNG pack fallback on failure. */
+        if (provider_enabled && movie_info.external_video && provider.decode_video_frame) {
+            uint32_t fps_num = movie_info.h.fps_num;
+            const uint32_t sub = movie_info.h.sub ? movie_info.h.sub : 1u;
+            if (fps_num && fps_num <= UINT_MAX / sub) fps_num *= sub;
+            else if (!fps_num) fps_num = 15u;
+            if (provider.decode_video_frame(movie_info.dir, (uint32_t)frame,
+                    fps_num, movie_info.h.fps_den ? movie_info.h.fps_den : 1u,
+                    &rgba, &w, &h) &&
+                rgba && w > 0 && h > 0 && w <= 8192 && h <= 8192 &&
                 (uint64_t)w * h * 4 <= FMV_DECODE_MAX) {
                 const size_t need = (size_t)w * h * 4;
                 SDL_LockMutex(s_mutex);
@@ -140,15 +182,36 @@
                     reserved = need;
                 }
                 SDL_UnlockMutex(s_mutex);
-                if (reserved) {
-                    int actual_w, actual_h;
-                    rgba = stbi_load_from_memory(file, (int)len, &actual_w, &actual_h, &n, 4);
-                    if (rgba && (actual_w != w || actual_h != h)) {
-                        stbi_image_free(rgba); rgba = NULL;
+                if (!reserved) { free(rgba); rgba = NULL; w = h = 0; }
+            } else {
+                if (rgba) free(rgba);
+                rgba = NULL; w = h = 0;
+            }
+        }
+
+        if (!rgba) {
+            frame_path(&movie_info, frame, path, sizeof path);
+            if (read_file(path, &file, &len)) {
+                if (stbi_info_from_memory(file, (int)len, &w, &h, &n) &&
+                    w > 0 && h > 0 && w <= 8192 && h <= 8192 &&
+                    (uint64_t)w * h * 4 <= FMV_DECODE_MAX) {
+                    const size_t need = (size_t)w * h * 4;
+                    SDL_LockMutex(s_mutex);
+                    if (!s_stopping && need <= FMV_DECODE_MAX - s_decoded_bytes) {
+                        s_decoded_bytes += need;
+                        reserved = need;
                     }
+                    SDL_UnlockMutex(s_mutex);
+                    if (reserved) {
+                        int actual_w, actual_h;
+                        rgba = stbi_load_from_memory(file, (int)len, &actual_w, &actual_h, &n, 4);
+                        if (rgba && (actual_w != w || actual_h != h)) {
+                            stbi_image_free(rgba); rgba = NULL;
+                        }
+                    }
                 }
+                free(file);
             }
-            free(file);
         }
         SDL_LockMutex(s_mutex);
         if (!s_stopping && job->movie == movie && job->frame == frame && job->state == 4) {
@@ -219,6 +282,9 @@
     memcpy(m->dir, dir, dir_len + 1);
     m->h = h;
     m->bound_stream = v3;
+    m->external_video = 0;
+    m->external_audio = 0;
+    m->audio_sectors = 0;
     m->sigs = (uint8_t *)malloc((size_t)bytes);
     if (!m->sigs) { free(b); return; }
     memcpy(m->sigs, b + header_bytes, (size_t)bytes);
@@ -229,6 +295,17 @@
     }
     s_index_bytes += (size_t)(bytes + lba_bytes);
     free(b);
+
+    /* Each source A/V stream is seven MDEC sectors plus one XA sector. */
+    if (v3 && s_external_provider_enabled && s_external_provider.prepare_movie) {
+        const uint32_t span = (uint32_t)(h.stream_lba_hi - h.stream_lba_lo) + 1u;
+        const uint32_t audio_sectors = (span % 8u) == 0u ? span / 8u : 0u;
+        int has_audio = 0;
+        m->external_video = s_external_provider.prepare_movie(
+            m->dir, &m->h, audio_sectors, &has_audio) ? 1 : 0;
+        m->external_audio = m->external_video && has_audio && audio_sectors ? 1 : 0;
+        m->audio_sectors = m->external_audio ? audio_sectors : 0u;
+    }
     ++s_nmovies;
 }
 
@@ -284,7 +361,77 @@
     s_enabled = 1;
 }
 
+int gpu_fmv_hd_set_external_provider(const FmvHdExternalProvider *provider) {
+    if (!provider || provider->struct_size < sizeof(FmvHdExternalProvider) ||
+        !provider->prepare_movie || !provider->decode_video_frame ||
+        !provider->decode_audio_sector || !provider->release_movie) return 0;
+    if (s_mutex) SDL_LockMutex(s_mutex);
+    if (s_init && s_external_provider.prepare_movie &&
+        (s_external_provider.prepare_movie != provider->prepare_movie ||
+         s_external_provider.decode_video_frame != provider->decode_video_frame ||
+         s_external_provider.decode_audio_sector != provider->decode_audio_sector ||
+         s_external_provider.release_movie != provider->release_movie)) {
+        if (s_mutex) SDL_UnlockMutex(s_mutex);
+        return 0;
+    }
+    s_external_provider = *provider;
+    s_external_provider_enabled = 1;
+    /* Reactivation rebinds existing indexes. prepare_movie is idempotent. */
+    for (int i = 0; i < s_nmovies; ++i) {
+        Movie *m = &s_movies[i];
+        if (!m->bound_stream) continue;
+        const uint32_t span = (uint32_t)(m->h.stream_lba_hi - m->h.stream_lba_lo) + 1u;
+        const uint32_t sectors = (span % 8u) == 0u ? span / 8u : 0u;
+        int has_audio = 0;
+        m->external_video = s_external_provider.prepare_movie(
+            m->dir, &m->h, sectors, &has_audio) ? 1 : 0;
+        m->external_audio = m->external_video && has_audio && sectors ? 1 : 0;
+        m->audio_sectors = m->external_audio ? sectors : 0u;
+    }
+    if (s_mutex) SDL_UnlockMutex(s_mutex);
+    return 1;
+}
+
+void gpu_fmv_hd_set_external_provider_enabled(int enabled) {
+    if (s_mutex) SDL_LockMutex(s_mutex);
+    s_external_provider_enabled = enabled ? 1 : 0;
+    if (s_mutex) SDL_UnlockMutex(s_mutex);
+}
+
+void gpu_fmv_hd_preload(void) { init_once(); }
+
+int gpu_fmv_hd_decode_external_audio_sector(int lba, uint8_t file,
+    uint8_t channel, uint8_t coding, int16_t *stereo_44100, uint32_t frames) {
+    if (!stereo_44100 || !frames || lba < 0 ||
+        file != 1u || channel != 1u || coding != 0x01u) return 0;
+    init_once();
+    if (!s_enabled || !s_mutex) return 0;
+
+    int ok = 0;
+    SDL_LockMutex(s_mutex);
+    const int provider_enabled = s_external_provider_enabled;
+    const FmvHdExternalProvider provider = s_external_provider;
+    if (provider_enabled && provider.decode_audio_sector) {
+        for (int i = 0; i < s_nmovies; ++i) {
+            const Movie *m = &s_movies[i];
+            if (!m->external_audio || !m->bound_stream ||
+                lba < m->h.stream_lba_lo || lba > m->h.stream_lba_hi) continue;
+            const uint32_t delta = (uint32_t)(lba - m->h.stream_lba_lo);
+            /* Audio occupies sector 7 of each confirmed 8-sector group. */
+            if ((delta % 8u) != 7u) break;
+            const uint32_t audio_sector = delta / 8u;
+            if (audio_sector >= m->audio_sectors) break;
+            ok = provider.decode_audio_sector(
+                m->dir, audio_sector, stereo_44100, frames);
+            break;
+        }
+    }
+    SDL_UnlockMutex(s_mutex);
+    return ok;
+}
+
 void gpu_fmv_hd_shutdown(void) {
+    gpu_fmv_hd_capture_abort();
     s_enabled = 0;
     if (s_mutex) {
         SDL_LockMutex(s_mutex);
@@ -299,6 +446,9 @@
         if (s_ring[i].rgba) stbi_image_free(s_ring[i].rgba);
     }
     for (int i = 0; i < s_nmovies; ++i) {
+        if ((s_movies[i].external_video || s_movies[i].external_audio) &&
+            s_external_provider.release_movie)
+            s_external_provider.release_movie(s_movies[i].dir);
         free(s_movies[i].sigs);
         free(s_movies[i].frame_lbas);
     }
@@ -336,6 +486,141 @@
     }
 }
 
+
+static void capture_clear(void) {
+    free(s_capture.frames);
+    memset(&s_capture, 0, sizeof(s_capture));
+    s_capture.last_frame_lba = -1;
+    s_capture.last_consumed_lba = -1;
+}
+void gpu_fmv_hd_capture_abort(void) {
+    capture_clear();
+    s_capture_pending_eof = 0;
+    s_capture_pending_generation = 0;
+    s_capture_pending_end_lba = -1;
+}
+
+static void capture_fail(void) {
+    free(s_capture.frames);
+    s_capture.frames = NULL;
+    s_capture.count = s_capture.capacity = 0;
+    s_capture.state = 2;
+}
+static int capture_append(const uint32_t *bgra, int src_w, int src_h,
+                          const FmvHdCaptureSource *source) {
+    if (s_capture.count >= FMV_CAPTURE_MAX_FRAMES) return 0;
+    if (s_capture.count == s_capture.capacity) {
+        size_t next = s_capture.capacity ? s_capture.capacity * 2u : 16u;
+        if (next > FMV_CAPTURE_MAX_FRAMES) next = FMV_CAPTURE_MAX_FRAMES;
+        if (next > SIZE_MAX / sizeof(*s_capture.frames)) return 0;
+        FmvHdCaptureFrame *p = (FmvHdCaptureFrame *)realloc(s_capture.frames,
+                                                    next * sizeof(*s_capture.frames));
+        if (!p) return 0;
+        s_capture.frames = p; s_capture.capacity = next;
+    }
+    FmvHdCaptureFrame *f = &s_capture.frames[s_capture.count];
+    signature(bgra,src_w,0,0,src_w,src_h,FMV_CAPTURE_SIG_W,FMV_CAPTURE_SIG_H,f->signature);
+    f->first_lba=source->first_lba; f->last_lba=source->last_lba;
+    f->decode_serial=source->decode_serial;
+    s_capture.last_frame_lba=f->first_lba;
+    s_capture.last_consumed_lba=f->last_lba;
+    s_capture.last_decode_serial=f->decode_serial;
+    ++s_capture.count;
+    return 1;
+}
+static int capture_write_index(int32_t end_lba) {
+    if (s_capture.state!=1 || s_capture.count<2u ||
+        end_lba<s_capture.last_consumed_lba || end_lba<s_capture.stream_lba ||
+        end_lba>(1<<30)) return 0;
+    const uint64_t sig_bytes=(uint64_t)s_capture.count*FMV_CAPTURE_SIG_BYTES;
+    const uint64_t lba_bytes=(uint64_t)s_capture.count*sizeof(int32_t);
+    if(sig_bytes+lba_bytes>FMV_FILE_MAX-sizeof(FmvHdIndexHeader)) return 0;
+    int32_t prev=-1, prev_end=-1;
+    for(size_t i=0;i<s_capture.count;i++){
+        const FmvHdCaptureFrame *f=&s_capture.frames[i];
+        if(f->first_lba<s_capture.stream_lba || f->last_lba<f->first_lba ||
+           f->last_lba>end_lba || (i && (f->first_lba<=prev || f->last_lba<prev_end))) return 0;
+        prev=f->first_lba; prev_end=f->last_lba;
+    }
+    FmvHdIndexHeader h; memset(&h,0,sizeof(h)); memcpy(h.magic,"FMVHD003",8);
+    h.frames=(uint32_t)s_capture.count; h.sig_w=FMV_CAPTURE_SIG_W; h.sig_h=FMV_CAPTURE_SIG_H;
+    h.sub=1; h.fps_num=0; h.fps_den=1;
+    h.src_w=(uint32_t)s_capture.width; h.src_h=(uint32_t)s_capture.height;
+    h.disp_w=(uint32_t)s_capture.width; h.disp_h=(uint32_t)s_capture.height;
+    h.off_x=0; h.off_y=0; h.stream_lba_lo=s_capture.stream_lba; h.stream_lba_hi=end_lba;
+    char target[1024],tmp[1060];
+    int n=snprintf(target,sizeof(target),"%s/FMVHD003_%d_%016llx.index.bin",
+      s_capture.directory,s_capture.stream_lba,(unsigned long long)s_capture.stream_generation);
+    if(n<0||(size_t)n>=sizeof(target))return 0;
+    n=snprintf(tmp,sizeof(tmp),"%s.tmp",target);if(n<0||(size_t)n>=sizeof(tmp))return 0;
+    FILE *existing=fopen(target,"rb");if(existing){fclose(existing);return 0;}
+    FILE *f=fopen(tmp,"wb");if(!f)return 0;
+    int ok=fwrite(&h,sizeof(h),1,f)==1;
+    for(size_t i=0;ok&&i<s_capture.count;i++)ok=fwrite(s_capture.frames[i].signature,FMV_CAPTURE_SIG_BYTES,1,f)==1;
+    for(size_t i=0;ok&&i<s_capture.count;i++)ok=fwrite(&s_capture.frames[i].first_lba,sizeof(int32_t),1,f)==1;
+    if(fflush(f)!=0)ok=0;if(fclose(f)!=0)ok=0;
+    if(ok&&rename(tmp,target)!=0)ok=0;if(!ok)remove(tmp);
+    return ok;
+}
+void gpu_fmv_hd_capture_note_eof(uint64_t generation,int32_t end_lba){
+    if(!generation||end_lba<0||end_lba>(1<<30))return;
+    s_capture_pending_eof=1;s_capture_pending_generation=generation;s_capture_pending_end_lba=end_lba;
+    if(s_capture.state==1&&s_capture.stream_generation==generation){
+        s_capture.end_seen=1;s_capture.end_lba=end_lba;
+    }
+}
+void gpu_fmv_hd_capture_stream_end(uint64_t generation){
+    const int matching=s_capture.state==1&&s_capture.stream_generation==generation;
+    const int pending=s_capture_pending_eof&&s_capture_pending_generation==generation;
+    const int have_end=matching&&((s_capture.end_seen&&s_capture.end_lba>=0)||pending);
+    const int32_t end_lba=s_capture.end_seen?s_capture.end_lba:s_capture_pending_end_lba;
+    if(have_end)(void)capture_write_index(end_lba);
+    capture_clear();
+    if(pending){s_capture_pending_eof=0;s_capture_pending_generation=0;s_capture_pending_end_lba=-1;}
+}
+void gpu_fmv_hd_capture_native_frame(const uint32_t *bgra,int src_w,int src_h,
+                                     const FmvHdCaptureSource *source){
+    const char *dir=getenv("PSX_FMV_HD_CAPTURE_DIR");
+    if(!dir||!dir[0]){if(s_capture.state)gpu_fmv_hd_capture_abort();return;}
+    if(!source||!bgra||src_w<=0||src_h<=0||src_w>8192||src_h>8192||
+       strlen(dir)>=sizeof(s_capture.directory)){
+        if(s_capture.state==1||s_capture.state==3)capture_fail();return;
+    }
+    const int changed=s_capture.state&&(s_capture.epoch!=source->epoch||
+       s_capture.stream_generation!=source->stream_generation||s_capture.stream_lba!=source->stream_lba||
+       strcmp(s_capture.directory,dir)!=0);
+    if(changed)capture_clear(); /* preserve an EOF already tagged for the incoming generation */
+    if(!s_capture.state){
+        s_capture.state=3;s_capture.epoch=source->epoch;s_capture.stream_generation=source->stream_generation;
+        s_capture.stream_lba=source->stream_lba;s_capture.width=src_w;s_capture.height=src_h;
+        memcpy(s_capture.directory,dir,strlen(dir)+1);
+        if(s_capture_pending_eof&&s_capture_pending_generation==source->stream_generation){
+            s_capture.end_seen=1;s_capture.end_lba=s_capture_pending_end_lba;
+        }else if(s_capture_pending_eof&&s_capture_pending_generation!=source->stream_generation){
+            s_capture_pending_eof=0;s_capture_pending_generation=0;s_capture_pending_end_lba=-1;
+        }
+    }
+    if(s_capture.state==2)return;
+    if(!source->source_valid||!source->stream_generation||source->stream_lba<0||
+       source->stream_lba>(1<<30)||source->delivered_lba<0||
+       source->first_lba<source->stream_lba||source->last_lba<source->first_lba||
+       source->last_lba>source->delivered_lba||source->last_lba>(1<<30)||
+       !source->decode_serial||!source->consumed_halfwords||
+       src_w!=s_capture.width||src_h!=s_capture.height){capture_fail();return;}
+    if(s_capture.count){
+        const FmvHdCaptureFrame *prev=&s_capture.frames[s_capture.count-1u];
+        if(source->decode_serial==s_capture.last_decode_serial){
+            if(source->first_lba==prev->first_lba&&source->last_lba==prev->last_lba)return;
+            capture_fail();return;
+        }
+        if(source->decode_serial!=s_capture.last_decode_serial+1u||
+           source->first_lba<=s_capture.last_frame_lba||
+           source->last_lba<s_capture.last_consumed_lba){capture_fail();return;}
+    }
+    if(s_capture.state==3)s_capture.state=1;
+    if(!capture_append(bgra,src_w,src_h,source))capture_fail();
+}
+
 static unsigned distance(const uint8_t *a, const uint8_t *b, size_t n) {
     unsigned d = 0;
     for (size_t i = 0; i < n; ++i) d += (unsigned)abs((int)a[i] - (int)b[i]);
diff --git a/runtime/tests/test_gpu_fmv_hd.cpp b/runtime/tests/test_gpu_fmv_hd.cpp
--- a/runtime/tests/test_gpu_fmv_hd.cpp
+++ b/runtime/tests/test_gpu_fmv_hd.cpp
@@ -26,9 +26,33 @@
 }
 static void check(bool ok,const char *why) {
     if(!ok){std::cerr<<why<<'\n';++failures;}
 }
+static uint32_t seen_audio_sector = UINT32_MAX;
+static int test_prepare_movie(const char *, const FmvHdIndexHeader *,
+                             uint32_t audio_sectors, int *has_audio) {
+    *has_audio = audio_sectors ? 1 : 0;
+    return 1;
+}
+static int test_decode_video(const char *, uint32_t, uint32_t, uint32_t,
+                             uint8_t **, int *, int *) { return 0; }
+static int test_decode_audio(const char *, uint32_t sector, int16_t *out,
+                             uint32_t frames) {
+    seen_audio_sector = sector;
+    for (uint32_t i=0;i<frames*2u;++i) out[i]=(int16_t)(sector+1u);
+    return 1;
+}
+static void test_release_movie(const char *) {}
+
 int main() {
+    FmvHdExternalProvider provider{};
+    provider.struct_size=sizeof(provider);
+    provider.prepare_movie=test_prepare_movie;
+    provider.decode_video_frame=test_decode_video;
+    provider.decode_audio_sector=test_decode_audio;
+    provider.release_movie=test_release_movie;
+    check(gpu_fmv_hd_set_external_provider(&provider)!=0,
+          "external provider registers before first FMV lookup");
     namespace fs=std::filesystem;
     const auto root=fs::temp_directory_path()/fs::path("psx-fmv-safety-"+
         std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
     fs::create_directories(root/"movie/frames");
@@ -145,8 +169,139 @@
     check(lookup() && output.rgba[0]==0,"CD seek generation restarts the same movie frame");
     gpu_fmv_hd_reset_tracking();
     check(lookup() && output.rgba[0]==0,"movie end/skip clears held frame identity");
     gpu_fmv_hd_shutdown();
+
+    /* Seven MDEC sectors followed by one XA sector: map audio by delivered LBA. */
+    auto ext=header;ext.frames=2;ext.stream_lba_lo=100;ext.stream_lba_hi=115;
+    {
+        std::ofstream out(root/"movie/index.bin",std::ios::binary);
+        out.write(reinterpret_cast<const char*>(&ext),sizeof ext);
+        const uint8_t sigs[2]={0,0};out.write(reinterpret_cast<const char*>(sigs),2);
+        const int32_t lbas[2]={100,108};
+        out.write(reinterpret_cast<const char*>(lbas),sizeof lbas);
+    }
+    gpu_fmv_hd_preload();
+    int16_t sector_pcm[4704*2]{};seen_audio_sector=UINT32_MAX;
+    check(gpu_fmv_hd_decode_external_audio_sector(107,1,1,1,sector_pcm,4704)==1 &&
+          seen_audio_sector==0 && sector_pcm[0]==1,
+          "first interleaved XA sector maps to AAC sector zero");
+    seen_audio_sector=UINT32_MAX;
+    check(gpu_fmv_hd_decode_external_audio_sector(115,1,1,1,sector_pcm,4704)==1 &&
+          seen_audio_sector==1 && sector_pcm[0]==2,
+          "last interleaved XA sector maps to AAC sector one");
+    check(!gpu_fmv_hd_decode_external_audio_sector(108,1,1,1,sector_pcm,4704),
+          "video sector is never replaced by AAC");
+    check(!gpu_fmv_hd_decode_external_audio_sector(107,1,2,1,sector_pcm,4704),
+          "wrong XA channel is never replaced by AAC");
+    check(!gpu_fmv_hd_decode_external_audio_sector(116,1,1,1,sector_pcm,4704),
+          "LBA outside the movie range is never replaced by AAC");
+    gpu_fmv_hd_shutdown();
+const auto capture_ok_dir=root/"capture-ok"; fs::create_directories(capture_ok_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_ok_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_ok_dir.string().c_str(),1);
+#endif
+    uint32_t native_pixels[64*64];
+    for(unsigned i=0;i<64u*64u;++i)native_pixels[i]=0xff000000u|((i*37u)&0x00ffffffu);
+    auto capture_frame=[&](uint32_t serial,int first,int last,int delivered,uint64_t gen){
+        FmvHdCaptureSource source{};source.epoch=9;source.stream_generation=gen;
+        source.stream_lba=100;source.delivered_lba=delivered;source.first_lba=first;
+        source.last_lba=last;source.decode_serial=serial;source.consumed_halfwords=256;
+        source.source_valid=1;gpu_fmv_hd_capture_native_frame(native_pixels,64,64,&source);
+    };
+    capture_frame(10,100,106,107,0x55u);
+    capture_frame(11,108,114,115,0x55u);
+    capture_frame(11,108,114,115,0x55u);
+    capture_frame(12,116,122,123,0x55u);
+    gpu_fmv_hd_capture_note_eof(0x55u,123);
+    gpu_fmv_hd_capture_stream_end(0x55u);
+    const auto captured_index=capture_ok_dir/"FMVHD003_100_0000000000000055.index.bin";
+    check(fs::exists(captured_index),"complete tagged CD stream writes FMVHD003 index");
+    if(fs::exists(captured_index)){
+        std::ifstream in(captured_index,std::ios::binary);FmvHdIndexHeader h{};
+        in.read(reinterpret_cast<char*>(&h),sizeof h);
+        check(std::memcmp(h.magic,"FMVHD003",8)==0&&h.frames==3&&h.stream_lba_lo==100&&
+              h.stream_lba_hi==123&&h.sig_w==64&&h.sig_h==64,
+              "index stream range includes exact XA EOF LBA");
+        in.seekg((std::streamoff)sizeof(h)+3*64*64,std::ios::beg);
+        int32_t lbas[3]={-1,-1,-1};in.read(reinterpret_cast<char*>(lbas),sizeof lbas);
+        check(in.good()&&lbas[0]==100&&lbas[1]==108&&lbas[2]==116,
+              "frame start LBAs are exact and strictly increasing");
+    }
+    const auto capture_bad_dir=root/"capture-bad";fs::create_directories(capture_bad_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_bad_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_bad_dir.string().c_str(),1);
+#endif
+    capture_frame(20,200,206,207,0x66u);capture_frame(21,199,210,210,0x66u);
+    capture_frame(22,220,226,227,0x66u); /* failed stream must not restart */
+    gpu_fmv_hd_capture_note_eof(0x66u,230);gpu_fmv_hd_capture_stream_end(0x66u);
+    check(fs::directory_iterator(capture_bad_dir)==fs::directory_iterator(),
+          "failed capture cannot resume after a later valid frame");
+
+    const auto capture_early_dir=root/"capture-eof-before-frame";fs::create_directories(capture_early_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_early_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_early_dir.string().c_str(),1);
+#endif
+    gpu_fmv_hd_capture_note_eof(0x77u,123); /* XA EOF can precede the first MDEC scanout. */
+    capture_frame(30,100,106,107,0x77u);
+    capture_frame(31,108,114,115,0x77u);
+    gpu_fmv_hd_capture_stream_end(0x77u);
+    check(fs::exists(capture_early_dir/"FMVHD003_100_0000000000000077.index.bin"),
+          "EOF received before the first native frame is retained for stream finalization");
+
+    const auto capture_no_eof_dir=root/"capture-no-eof";fs::create_directories(capture_no_eof_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_no_eof_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_no_eof_dir.string().c_str(),1);
+#endif
+    capture_frame(40,300,306,307,0x88u);
+    capture_frame(41,308,314,315,0x88u);
+    gpu_fmv_hd_capture_stream_end(0x88u);
+    check(fs::directory_iterator(capture_no_eof_dir)==fs::directory_iterator(),
+          "stream without XA EOF never writes an FMVHD003 index");
+    const auto capture_generation_dir=root/"capture-generation-transition";
+    fs::create_directories(capture_generation_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_generation_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_generation_dir.string().c_str(),1);
+#endif
+    capture_frame(70,500,506,507,0xAAu); /* old stream still owns a held native frame */
+    gpu_fmv_hd_capture_note_eof(0xBBu,523); /* incoming stream ended before its first MDEC scanout */
+    capture_frame(71,600,606,607,0xBBu);
+    capture_frame(72,608,614,615,0xBBu);
+    gpu_fmv_hd_capture_stream_end(0xBBu);
+    check(fs::exists(capture_generation_dir/"FMVHD003_100_00000000000000bb.index.bin"),
+          "pending EOF for new generation survives an old-stream identity change");
+
+    const auto capture_abort_dir=root/"capture-explicit-abort";
+    fs::create_directories(capture_abort_dir);
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR",capture_abort_dir.string().c_str());
+#else
+    setenv("PSX_FMV_HD_CAPTURE_DIR",capture_abort_dir.string().c_str(),1);
+#endif
+    gpu_fmv_hd_capture_note_eof(0x99u,923);
+    gpu_fmv_hd_capture_abort();
+    capture_frame(80,900,906,907,0x99u);
+    capture_frame(81,908,914,915,0x99u);
+    gpu_fmv_hd_capture_stream_end(0x99u);
+    check(fs::directory_iterator(capture_abort_dir)==fs::directory_iterator(),
+          "explicit capture abort drops pending EOF for the old stream");
+
+#ifdef _WIN32
+    _putenv_s("PSX_FMV_HD_CAPTURE_DIR","");
+#else
+    unsetenv("PSX_FMV_HD_CAPTURE_DIR");
+#endif
+
     fs::remove_all(root);
+    if(!failures)std::cout<<"PASS FMV bounds, lifecycle, guest timeline and external audio sectors\n";
-    if(!failures)std::cout<<"PASS FMV bounds, lifecycle and guest timeline\n";
     return failures?1:0;
 }

diff --git a/runtime/tests/test_ps1b109_xa_eof_model.c b/runtime/tests/test_ps1b109_xa_eof_model.c
--- a/runtime/tests/test_ps1b109_xa_eof_model.c
+++ b/runtime/tests/test_ps1b109_xa_eof_model.c
@@ -11,6 +11,25 @@
 uint32_t debug_guest_ra(void) { return 0; }
 static int failures;
 static uint8_t sector_file = 0x01, sector_channel = 0x13, sector_submode = 0xE4;
+static uint8_t sector_coding = 0x04;
+static int external_audio_enabled, external_audio_calls, pushed_audio_frames;
+int gpu_fmv_hd_decode_external_audio_sector(int lba, uint8_t file,
+    uint8_t channel, uint8_t coding, int16_t *pcm, uint32_t frames) {
+    if (!external_audio_enabled || lba != 54252 || file != 1 || channel != 1 ||
+        coding != 0x01 || frames != 4704) return 0;
+    ++external_audio_calls;
+    memset(pcm, 0, frames * 2u * sizeof(*pcm));
+    return 1;
+}
+static int capture_note_calls;
+static uint64_t capture_note_generation;
+static int32_t capture_note_lba;
+void gpu_fmv_hd_capture_note_eof(uint64_t generation, int32_t end_lba) {
+    ++capture_note_calls;
+    capture_note_generation = generation;
+    capture_note_lba = end_lba;
+}
+void gpu_fmv_hd_capture_stream_end(uint64_t generation) { (void)generation; }
 void psx_irq_raise(uint32_t a, uint32_t b) { (void)b; i_stat |= 1u << a; }
 void event_ring_record(uint16_t a, uint8_t b) { (void)a; (void)b; }
 void event_ring_record_aux(uint16_t a, uint8_t b, uint32_t c) { (void)a; (void)b; (void)c; }
@@ -17,7 +36,7 @@
 void audio_trace_event(uint16_t a, uint32_t b, uint32_t c) { (void)a; (void)b; (void)c; }
 uint32_t interrupts_get_cycles_since_vblank(void) { return 0; }
 int dma_cdrom_transfer_active(void) { return 0; }
-void spu_cd_audio_push(const int16_t *a, int b) { (void)a; (void)b; }
+void spu_cd_audio_push(const int16_t *a, int b) { (void)a; pushed_audio_frames += b; }
 void spu_cd_audio_reset(void) {}
 int psx_netplay_active(void) { return 0; }
 int psx_netplay_cd_bisect_active(void) { return 0; }
@@ -35,7 +54,7 @@
     b[16] = b[20] = sector_file;
     b[17] = b[21] = sector_channel;
     b[18] = b[22] = sector_submode;
-    b[19] = b[23] = 0x04;
+    b[19] = b[23] = sector_coding;
     return 1;
 }
 int iso_read_subq(void *p, uint32_t lba, uint8_t *b, int n, int *v) {
@@ -71,6 +90,53 @@
     int n = 54252 + 150;
     read_sector_at(n / 4500, n / 75 % 60, n % 75);
 }
+static void external_audio_replacement_keeps_stream_active(void) {
+    external_audio_enabled = 1;
+    external_audio_calls = 0;
+    pushed_audio_frames = 0;
+    sector_file = 0x01;
+    sector_channel = 0x01;
+    sector_coding = 0x01;
+    sector_submode = 0x64; /* realtime + audio + Form 2; no EOF */
+    deliver("octoshock-2.2.2", 0x40, 0x01);
+    CHECK(external_audio_calls == 1, "matching XA sector is replaced through the MP4 AAC provider");
+    CHECK(pushed_audio_frames == 4704, "one XA sector supplies exactly 4704 stereo PCM frames");
+    CHECK(xa_stream_active == 1, "external AAC replacement leaves XA streaming active");
+    CHECK(xa_stream_file == 0x01 && xa_stream_channel == 0x01 &&
+          xa_stream_coding == 0x01, "external AAC replacement retains XA stream identity");
+    external_audio_enabled = 0;
+    sector_channel = 0x13;
+    sector_coding = 0x04;
+    sector_submode = 0xE4;
+}
+static void eof_delivery_reports_exact_source_lba(void) {
+    set_model("PSX_CD_XA_EOF_MODEL", "");
+    cdrom_init("synthetic");
+    psx_cycle_count = 0;
+    s_nymashock_drive = 0;
+    mode_reg = 0xC8;
+    filter_file = 0x01;
+    filter_channel = 0x13;
+    sector_file = 0x01;
+    sector_channel = 0x13;
+    sector_coding = 0x04;
+    sector_submode = 0xE4;
+    reading = 1;
+    const int absolute = 54252 + 150;
+    read_min = absolute / 4500;
+    read_sec = absolute / 75 % 60;
+    read_sect = absolute % 75;
+    capture_note_calls = 0;
+    const uint64_t expected_generation = cdrom_get_stream_generation();
+    (void)deliver_read_sector_with_raw(NULL, 0);
+    CHECK(capture_note_calls == 1,
+          "delivered XA EOF invokes the FMV capture boundary callback once");
+    CHECK(capture_note_generation == expected_generation,
+          "XA EOF callback carries the active CD stream generation");
+    CHECK(capture_note_lba == 54252 && last_sector_lba == 54252,
+          "XA EOF callback carries the exact delivered sector LBA");
+}
+
 int main(void) {
     deliver("", 0xC8, 0x13);
     CHECK(xa_data_end_pending == 1, "default: EOF sector on the filter raises data end");
@@ -85,6 +151,8 @@
     CHECK(xa_data_end_pending == 0, "octoshock: off-filter EOF sector raises nothing");
     deliver("default", 0xC8, 0x11);
     CHECK(xa_data_end_pending == 0, "default: off-filter EOF sector raises nothing");
+    external_audio_replacement_keeps_stream_active();
+    eof_delivery_reports_exact_source_lba();
     printf("failures=%d\n", failures);
     return failures ? 1 : 0;
 }
diff --git a/runtime/src/mdec.c b/runtime/src/mdec.c
--- a/runtime/src/mdec.c
+++ b/runtime/src/mdec.c
@@ -116,6 +116,13 @@
 
 static MDECState mdec;
 
+/* Host-only input provenance. It is deliberately absent from the MDEC
+ * snapshot wire format and is invalidated for restored in-flight input. */
+static MDECInputSourceTag *s_mdec_input_source;
+static uint32_t s_mdec_input_source_cap;
+static int s_mdec_input_source_failed;
+static MDECDecodeSourceRange s_mdec_last_color_source;
+
 #define MDEC_TRACE_CAP 4096u
 static MDECDebugEvent mdec_trace[MDEC_TRACE_CAP];
 static uint64_t mdec_trace_seq;
@@ -173,6 +180,45 @@
     return 1;
 }
 
+static int ensure_input_source_capacity(uint32_t halfwords) {
+    if (halfwords <= s_mdec_input_source_cap) return 1;
+    uint32_t new_cap = s_mdec_input_source_cap ? s_mdec_input_source_cap : 256u;
+    while (new_cap < halfwords) {
+        if (new_cap > UINT32_MAX / 2u) {
+            new_cap = halfwords;
+            break;
+        }
+        new_cap *= 2u;
+    }
+    if ((size_t)new_cap > SIZE_MAX / sizeof(*s_mdec_input_source)) return 0;
+    MDECInputSourceTag *next = (MDECInputSourceTag *)realloc(
+        s_mdec_input_source, (size_t)new_cap * sizeof(*s_mdec_input_source));
+    if (!next) return 0;
+    s_mdec_input_source = next;
+    s_mdec_input_source_cap = new_cap;
+    return 1;
+}
+
+static void mdec_input_source_store(uint32_t index,
+                                   const MDECInputSourceTag *source) {
+    /* The ordinary path allocates nothing. Once enabled, ordinary CPU or
+     * untagged DMA input explicitly writes an invalid tag over stale metadata. */
+    if (!source && !s_mdec_input_source) return;
+    if (!ensure_input_source_capacity(index + 1u)) {
+        s_mdec_input_source_failed = 1;
+        return;
+    }
+    MDECInputSourceTag *slot = &s_mdec_input_source[index];
+    slot->lba = -1;
+    slot->stream_generation = 0;
+    slot->valid = 0;
+    if (source && source->valid && source->lba >= 0 &&
+        source->stream_generation != 0u) {
+        *slot = *source;
+        slot->valid = 1;
+    }
+}
+
 static int ensure_output_capacity(uint32_t bytes) {
     if (bytes <= mdec.output_cap) return 1;
     uint32_t new_cap = mdec.output_cap ? mdec.output_cap : 4096u;
@@ -658,8 +704,47 @@
  * this per display-frame to tell "MDEC is actively producing frames" (FMV)
  * from idle. */
 static volatile uint32_t g_mdec_decode_count = 0;
+static volatile uint32_t g_mdec_color_decode_count = 0;
 uint32_t mdec_get_decode_count(void) { return g_mdec_decode_count; }
+uint32_t mdec_get_color_decode_count(void) { return g_mdec_color_decode_count; }
 
+int mdec_get_last_color_decode_source(MDECDecodeSourceRange *out) {
+    if (out) *out = s_mdec_last_color_source;
+    return s_mdec_last_color_source.valid ? 1 : 0;
+}
+
+static void mdec_publish_color_source(uint32_t consumed_halfwords) {
+    s_mdec_last_color_source.first_lba = -1;
+    s_mdec_last_color_source.last_lba = -1;
+    s_mdec_last_color_source.stream_generation = 0;
+    s_mdec_last_color_source.consumed_halfwords = consumed_halfwords;
+    s_mdec_last_color_source.valid = 0;
+
+    if (s_mdec_input_source_failed || !s_mdec_input_source ||
+        consumed_halfwords == 0u ||
+        consumed_halfwords > s_mdec_input_source_cap ||
+        mdec.decode_stop_reason != MDEC_STOP_INPUT_END ||
+        mdec.decode_macroblocks == 0u)
+        return;
+
+    const MDECInputSourceTag *first = &s_mdec_input_source[0];
+    if (!first->valid || first->lba < 0 || first->stream_generation == 0u)
+        return;
+    int32_t previous_lba = first->lba;
+    for (uint32_t i = 1; i < consumed_halfwords; ++i) {
+        const MDECInputSourceTag *tag = &s_mdec_input_source[i];
+        if (!tag->valid || tag->lba < previous_lba ||
+            tag->stream_generation != first->stream_generation)
+            return;
+        previous_lba = tag->lba;
+    }
+
+    s_mdec_last_color_source.first_lba = first->lba;
+    s_mdec_last_color_source.last_lba = previous_lba;
+    s_mdec_last_color_source.stream_generation = first->stream_generation;
+    s_mdec_last_color_source.valid = 1;
+}
+
 static void execute_decode(void) {
     uint32_t pos = 0;
     uint32_t end = mdec.input_count;
@@ -685,6 +770,15 @@
         return;
     }
 
+    /* Only colour MDEC commands are video frames; luma-only 4/8-bit decodes
+     * are texture decompression and must not advance the FMV timeline serial. */
+    g_mdec_color_decode_count++;
+    s_mdec_last_color_source.first_lba = -1;
+    s_mdec_last_color_source.last_lba = -1;
+    s_mdec_last_color_source.stream_generation = 0;
+    s_mdec_last_color_source.consumed_halfwords = 0;
+    s_mdec_last_color_source.valid = 0;
+
     while (pos < end) {
         int16_t crblk[64];
         int16_t cbblk[64];
@@ -702,6 +796,7 @@
         mdec.decode_stop_reason = MDEC_STOP_INPUT_END;
     }
     mdec.decode_input_pos = pos;
+    mdec_publish_color_source(pos);
     /* FMV detector: stamp colour (15/24-bit) decodes only — streamed video.
      * The 4/8-bit luma path above is texture decompression, not video. */
     mdec_last_color_decode_cycle = psx_cycle_count;
@@ -745,6 +840,7 @@
     mdec.input_count = 0;
     mdec.input_full = 0;
     mdec.busy = 1;
+    s_mdec_input_source_failed = 0;
 
     switch (value >> 29) {
         case MDEC_CMD_DECODE:
@@ -768,10 +864,13 @@
     }
 }
 
-static void write_data(uint32_t value) {
+static void write_data_with_source(uint32_t value,
+                                     const MDECInputSourceTag *source) {
     if (mdec.busy && mdec.input_count < mdec.expected_halfwords) {
+        mdec_input_source_store(mdec.input_count, source);
         mdec.input[mdec.input_count++] = (uint16_t)value;
         if (mdec.input_count < mdec.expected_halfwords) {
+            mdec_input_source_store(mdec.input_count, source);
             mdec.input[mdec.input_count++] = (uint16_t)(value >> 16);
         }
         if (mdec.input_count >= mdec.expected_halfwords) {
@@ -783,6 +882,10 @@
     begin_command(value);
 }
 
+static void write_data(uint32_t value) {
+    write_data_with_source(value, NULL);
+}
+
 int mdec_recently_active(uint32_t within_frames) {
     /* Guest-cycle hysteresis (not host s_frame_count). Present-skip / Replay
      * leave s_frame_count stale so a single decode looked "recent" forever
@@ -806,6 +909,13 @@
 #include "mdec_source_profile.inc"
 
 void mdec_init(void) {
+    free(s_mdec_input_source);
+    s_mdec_input_source = NULL;
+    s_mdec_input_source_cap = 0;
+    s_mdec_input_source_failed = 0;
+    memset(&s_mdec_last_color_source, 0, sizeof(s_mdec_last_color_source));
+    s_mdec_last_color_source.first_lba = -1;
+    s_mdec_last_color_source.last_lba = -1;
     memset(&mdec, 0, sizeof(mdec));
     memset(mdec_trace, 0, sizeof(mdec_trace));
     mdec_trace_seq = 0;
@@ -942,6 +1052,17 @@
     write_data(value);
 }
 
+void mdec_dma_write_word_with_source(uint32_t value,
+                                     const MDECInputSourceTag *source) {
+    /* The optional source-MDEC controller has its own authored data path and
+     * does not claim exact per-halfword source provenance. */
+    if (source_mdec_enabled) {
+        mdec_dma_write_word(value);
+        return;
+    }
+    write_data_with_source(value, source);
+}
+
 /* Feed up to `max_words` from a contiguous LE word source (DMA ch0). Stops
  * early if the FIFO becomes not-ready after a decode completes mid-burst.
  * Guest bytes + decode triggers match N× mdec_dma_write_word. */
@@ -959,8 +1080,10 @@
             if (n > need_words) n = need_words;
             for (uint32_t i = 0; i < n; i++) {
                 uint32_t value = src[moved++];
+                mdec_input_source_store(mdec.input_count, NULL);
                 mdec.input[mdec.input_count++] = (uint16_t)value;
                 if (mdec.input_count < mdec.expected_halfwords) {
+                    mdec_input_source_store(mdec.input_count, NULL);
                     mdec.input[mdec.input_count++] = (uint16_t)(value >> 16);
                 }
             }
@@ -1297,6 +1420,20 @@
     if (source_mdec_enabled &&
         !mdec_source_tail_read(r.p, (uint32_t)(r.end-r.p), 1)) return 0;
     mdec = next;
+    /* MDEC source tags are host-only. Restored in-flight words are readable
+     * for gameplay, but the source interval remains untrusted. */
+    if (s_mdec_input_source && next.input_count) {
+        uint32_t clear_count = next.input_count < s_mdec_input_source_cap
+                             ? next.input_count : s_mdec_input_source_cap;
+        for (uint32_t i = 0; i < clear_count; ++i)
+            s_mdec_input_source[i].valid = 0;
+    }
+    s_mdec_input_source_failed = next.input_count ? 1 : 0;
+    s_mdec_last_color_source.first_lba = -1;
+    s_mdec_last_color_source.last_lba = -1;
+    s_mdec_last_color_source.stream_generation = 0;
+    s_mdec_last_color_source.consumed_halfwords = 0;
+    s_mdec_last_color_source.valid = 0;
     mdec_last_color_decode_cycle = age == MDEC_SNAP_AGE_NEVER || age > psx_cycle_count
                                 ? MDEC_NEVER_DECODED : psx_cycle_count - age;
     return 1;
diff --git a/runtime/include/mdec.h b/runtime/include/mdec.h
--- a/runtime/include/mdec.h
+++ b/runtime/include/mdec.h
@@ -12,6 +12,24 @@
 void mdec_write(uint32_t addr, uint32_t value);
 
 void mdec_dma_write_word(uint32_t value);
+/* Exact CD-origin tag attached to one DMA0 input word. Both halfwords inherit
+ * the source identity; an invalid word remains explicitly untrusted. */
+typedef struct MDECInputSourceTag {
+    int32_t lba;
+    uint64_t stream_generation;
+    uint8_t valid;
+} MDECInputSourceTag;
+/* Source interval for the halfwords actually consumed by the latest colour decode. */
+typedef struct MDECDecodeSourceRange {
+    int32_t first_lba;
+    int32_t last_lba;
+    uint64_t stream_generation;
+    uint32_t consumed_halfwords;
+    uint8_t valid;
+} MDECDecodeSourceRange;
+void mdec_dma_write_word_with_source(uint32_t value,
+                                      const MDECInputSourceTag *source);
+int mdec_get_last_color_decode_source(MDECDecodeSourceRange *out);
 uint32_t mdec_dma_read_word(void);
 /* Contiguous LE bursts — bit-identical to N× word helpers; MotK FMV DMA. */
 uint32_t mdec_dma_write_words(const uint32_t *src, uint32_t max_words);
@@ -77,9 +95,10 @@
     uint32_t underruns;
 } MDECDebugEvent;
 
-/* Monotonic decode-invocation counter — frontend FMV detector samples this
- * per display-frame to detect active MDEC video (FMV) vs idle. */
+/* Monotonic decode-invocation counter (all MDEC decode commands). */
 uint32_t mdec_get_decode_count(void);
+/* Monotonic colour-only decode serial (15/24-bit video; excludes luma texture decode). */
+uint32_t mdec_get_color_decode_count(void);
 
 void mdec_debug_get_state(MDECDebugState *out);
 uint64_t mdec_debug_get_event_total(void);
diff --git a/runtime/src/main.cpp b/runtime/src/main.cpp
--- a/runtime/src/main.cpp
+++ b/runtime/src/main.cpp
@@ -33,2 +33,4 @@
 #include "cdrom.h"
+#include "gpu_fmv_hd.h"
+#include "mdec.h"
 #include "turbo_loads_gate.h"
@@ -11783,9 +11783,27 @@
                             pin_43 ? 1 : 0, 0 /* full width */,
                             psx_cycle_count, s_frame_count, s_fmv_timeline_epoch,
                             cdrom_get_stream_generation(), cdrom_get_stream_start_lba(),
                             cdrom_get_delivered_lba(),
+                            ([&]() {
+                                if (depth24_frame) {
+                                    MDECDecodeSourceRange decoded_source = { -1, -1, 0, 0, 0 };
+                                    const int source_available = mdec_get_last_color_decode_source(&decoded_source);
+                                    FmvHdCaptureSource capture = {};
+                                    capture.epoch = s_fmv_timeline_epoch;
+                                    capture.stream_generation = cdrom_get_stream_generation();
+                                    capture.stream_lba = cdrom_get_stream_start_lba();
+                                    capture.delivered_lba = cdrom_get_delivered_lba();
+                                    capture.first_lba = decoded_source.first_lba;
+                                    capture.last_lba = decoded_source.last_lba;
+                                    capture.decode_serial = mdec_get_color_decode_count();
+                                    capture.consumed_halfwords = decoded_source.consumed_halfwords;
+                                    capture.source_valid = (uint8_t)(source_available &&
+                                        decoded_source.stream_generation == capture.stream_generation);
+                                    gpu_fmv_hd_capture_native_frame(sdl_pixel_buf, src_w, src_h, &capture);
+                                }
+                                return mdec_get_color_decode_count();
+                            }()));
-                            mdec_get_decode_count());
         netplay_note_present();
     } else {
     if ((!sdl_renderer || !sdl_texture) && ensure_sw_sdl_present() != 0)
         return ep;

diff --git a/runtime/tests/test_mdec_mono_packing.c b/runtime/tests/test_mdec_mono_packing.c
--- a/runtime/tests/test_mdec_mono_packing.c
+++ b/runtime/tests/test_mdec_mono_packing.c
@@ -21,8 +21,51 @@
     return state.output_size == expected;
 }
 
+static MDECDecodeSourceRange decode_color_with_sources(
+    const MDECInputSourceTag source[6]) {
+    MDECDecodeSourceRange result = { -1, -1, 0, 0, 0 };
+    mdec_write(MDEC_STATUS, 0xE0000000u);
+    mdec_write(MDEC_DATA, 0x30000006u); /* 24-bit colour, six input words */
+    for (unsigned i = 0; i < 6; ++i)
+        mdec_dma_write_word_with_source(0xFE000000u, &source[i]);
+    (void)mdec_get_last_color_decode_source(&result);
+    return result;
+}
+
+static void test_color_source_provenance(void) {
+    MDECInputSourceTag source[6];
+    for (unsigned i = 0; i < 6; ++i) {
+        source[i].lba = 100 + (int32_t)(i / 2u);
+        source[i].stream_generation = 0x1122334455667788ull;
+        source[i].valid = 1;
+    }
+    MDECDecodeSourceRange result = decode_color_with_sources(source);
+    CHECK(result.valid && result.first_lba == 100 && result.last_lba == 102 &&
+          result.stream_generation == 0x1122334455667788ull &&
+          result.consumed_halfwords == 12,
+          "colour decode aggregates exact consumed halfwords into one source interval");
+
+    source[3].valid = 0;
+    result = decode_color_with_sources(source);
+    CHECK(!result.valid,
+          "one untagged consumed halfword rejects colour provenance");
+
+    source[3].valid = 1;
+    source[3].stream_generation++;
+    result = decode_color_with_sources(source);
+    CHECK(!result.valid,
+          "mixed stream generations reject colour provenance");
+
+    source[3].stream_generation--;
+    source[4].lba = 99;
+    result = decode_color_with_sources(source);
+    CHECK(!result.valid,
+          "decreasing source LBA rejects colour provenance");
+}
+
 int main(void) {
     mdec_init();
+    const uint32_t color_serial_before = mdec_get_color_decode_count();
     for (unsigned depth = 0; depth < 2; ++depth) {
         for (unsigned sign = 0; sign < 2; ++sign) {
             for (unsigned padding = 0; padding < 2; ++padding) {
@@ -73,8 +116,14 @@
         }
     }
     CHECK((levels & 0x8101u) == 0x8101u, "DC sweep covers low, mid and high output");
+    CHECK(mdec_get_color_decode_count() == color_serial_before,
+          "4/8-bit luma-only decodes do not advance the colour video serial");
+    test_color_source_provenance();
     /* Preserve the existing 24-bit output/BUSY boundary control. */
+    const uint32_t color_serial_before_control = mdec_get_color_decode_count();
     int control = mdec_busy_drain_control();
+    CHECK(mdec_get_color_decode_count() == color_serial_before_control + 1u,
+          "one 24-bit MDEC decode advances the colour video serial once");
     if (failures || control) return 1;
     puts("PASS: monochrome packing, padding, signed rounding and colour drain");
     return 0;
diff --git a/runtime/src/cdrom.c b/runtime/src/cdrom.c
--- a/runtime/src/cdrom.c
+++ b/runtime/src/cdrom.c
@@ -24,6 +24,7 @@
 #include "psx_cycles.h"
 #include "psx_netplay.h"
 #include "savestate.h"
+#include "gpu_fmv_hd.h"
 #include <stdio.h>
 #include <string.h>
 #include <stdlib.h>
@@ -188,6 +189,38 @@
 static int s_ring_read;      /* slot announced by the current data-ready IRQ */
 static int s_ring_write;     /* slot most recently filled */
 static CdSectorBuf s_data_fifo; /* BFRD-latched bytes; IRQs cannot replace them */
+
+/* Host-only source provenance. Do not serialize these tags: after savestate
+ * restore they are invalidated, so FMV index capture must fail closed. */
+static int s_sector_ring_source_lba[CDROM_NUM_SECTOR_BUFFERS];
+static uint64_t s_sector_ring_source_generation[CDROM_NUM_SECTOR_BUFFERS];
+static int s_data_fifo_source_lba = -1;
+static uint64_t s_data_fifo_source_generation;
+static int s_source_sector_lba = -1;
+static uint64_t s_source_sector_generation;
+static int s_source_sector_size;
+static int s_source_fifo_lba = -1;
+static uint64_t s_source_fifo_generation;
+static int s_source_fifo_tag_end;
+
+static void cdrom_source_provenance_reset_buffers(void) {
+    for (int i = 0; i < CDROM_NUM_SECTOR_BUFFERS; ++i) {
+        s_sector_ring_source_lba[i] = -1;
+        s_sector_ring_source_generation[i] = 0;
+    }
+    s_data_fifo_source_lba = -1;
+    s_data_fifo_source_generation = 0;
+    s_source_sector_lba = -1;
+    s_source_sector_generation = 0;
+    s_source_sector_size = 0;
+}
+
+static void cdrom_source_provenance_reset_all(void) {
+    cdrom_source_provenance_reset_buffers();
+    s_source_fifo_lba = -1;
+    s_source_fifo_generation = 0;
+    s_source_fifo_tag_end = 0;
+}
 static uint64_t s_ring_dropped;   /* unread slot overwritten: guest a ring behind */
 
 
@@ -201,6 +234,8 @@
     if (!(request_reg & CDROM_REQUEST_BFRD) || rb_available() ||
         sector->size <= 0 || (!requested && sector->pos >= sector->size)) return;
     s_data_fifo = *sector;
+    s_data_fifo_source_lba = s_sector_ring_source_lba[s_ring_read];
+    s_data_fifo_source_generation = s_sector_ring_source_generation[s_ring_read];
     s_data_fifo.pos = 0;
     sector->pos = sector->size;
 }
@@ -1558,6 +1593,38 @@
         return 0;
     }
 
+    /* One confirmed stereo XA sector becomes exactly 4704 frames at 44.1 kHz.
+     * Feed AAC through the same CD volume and SPU CD-input bus. */
+    if (file == 1u && channel == 1u && coding == 0x01u) {
+        int16_t external_pcm[XA_MAX_44100_FRAMES * 2];
+        const uint32_t external_frames =
+            (uint32_t)(((uint64_t)XA_NATIVE_FRAMES * 44100u) / 37800u);
+        if (((uint64_t)XA_NATIVE_FRAMES * 44100u) % 37800u == 0u &&
+            external_frames <= XA_MAX_44100_FRAMES &&
+            gpu_fmv_hd_decode_external_audio_sector(
+                lba, file, channel, coding, external_pcm, external_frames)) {
+            /* Preserve XA stream identity/cadence while discarding the predictor
+             * history that no longer matches the substituted AAC sector. */
+            if (!xa_stream_active || xa_stream_file != file ||
+                xa_stream_channel != channel || xa_stream_coding != coding) {
+                xa_reset_decode();
+                xa_stream_file = file;
+                xa_stream_channel = channel;
+                xa_stream_coding = coding;
+                xa_stream_active = 1;
+            }
+            xa_hist_l[0] = xa_hist_l[1] = 0;
+            xa_hist_r[0] = xa_hist_r[1] = 0;
+            cd_apply_decode_volume(external_pcm, (int)external_frames);
+            xa_zero_scan(external_pcm, (int)external_frames, lba, 1);
+            spu_cd_audio_push(external_pcm, (int)external_frames);
+            trace_cdrom('M', 0,
+                ((uint32_t)file << 24) | ((uint32_t)channel << 16) |
+                ((uint32_t)coding << 8) | (external_frames / 32u), 0);
+            return 1;
+        }
+    }
+
     int stereo = (coding & 0x01u) != 0;
     int rate_code = (coding >> 2) & 0x03;
     int depth_code = (coding >> 4) & 0x03;
@@ -1636,6 +1703,9 @@
         if (loaded > 0) {
             memcpy(s_source_fifo, s_source_sector, (size_t)loaded);
             s_source_sector_unloaded = 0;
+            s_source_fifo_lba = s_source_sector_lba;
+            s_source_fifo_generation = s_source_sector_generation;
+            s_source_fifo_tag_end = loaded;
             /* Diagnostics only: the ring slot this sector came from is taken. */
             s_sector_ring[s_ring_write].pos = s_sector_ring[s_ring_write].size;
         } else {
@@ -1643,6 +1713,9 @@
             memset(s_source_fifo + WHOLE_SECTOR_SIZE, 0,
                    SOURCE_FIFO_BYTES - WHOLE_SECTOR_SIZE);
             loaded = SOURCE_FIFO_BYTES;
+            s_source_fifo_lba = s_source_sector_lba;
+            s_source_fifo_generation = s_source_sector_generation;
+            s_source_fifo_tag_end = s_source_sector_size;
         }
         s_source_fifo_rd = 0;
         s_source_fifo_end = loaded;
@@ -1651,12 +1724,19 @@
     } else {
         s_source_fifo_rd = 0;
         s_source_fifo_end = 0;
+        s_source_fifo_lba = -1;
+        s_source_fifo_generation = 0;
+        s_source_fifo_tag_end = 0;
     }
 }
 
-static void source_fifo_sector_delivered(const uint8_t *data, int size) {
+static void source_fifo_sector_delivered(const uint8_t *data, int size,
+                                         int lba, uint64_t generation) {
     memcpy(s_source_sector, data, (size_t)size);
     s_source_sector_unloaded = size;
+    s_source_sector_lba = lba;
+    s_source_sector_generation = generation;
+    s_source_sector_size = size;
 }
 
 static int read_sector_at_with_raw(int min, int sec, int sect,
@@ -1733,10 +1813,13 @@
             wb->size = SECTOR_SIZE;
         }
         wb->pos = 0;
+        s_sector_ring_source_lba[wi] = lba;
+        s_sector_ring_source_generation[wi] = s_stream_generation;
         s_ring_write = wi;
         history_bytes = wb->data;
         history_size = wb->size;
-        if (s_source_fifo_model) source_fifo_sector_delivered(wb->data, wb->size);
+        if (s_source_fifo_model)
+            source_fifo_sector_delivered(wb->data, wb->size, lba, s_stream_generation);
     }
 
     if (delivery.data_delivered) {
@@ -1792,6 +1875,7 @@
         s_sector_ring[i].size = 0;
         s_sector_ring[i].pos = 0;
     }
+    cdrom_source_provenance_reset_buffers();
     s_ring_read = 0;
     s_ring_write = 0;
     request_reg &= (uint8_t)~CDROM_REQUEST_BFRD;
@@ -2197,6 +2281,7 @@
                                            supplied_raw);
     advance_msf(&read_min, &read_sec, &read_sect);
     if (xa_data_end_pending) {
+        gpu_fmv_hd_capture_note_eof(s_stream_generation, last_sector_lba);
         xa_data_end_pending = 0;
         response_clear();
         response_push(stat_reg);
@@ -2544,6 +2629,7 @@
             seek_sec = bcd_to_bin(param_fifo[1]);
             seek_sect = bcd_to_bin(param_fifo[2]);
             s_setloc_lba = msf_to_lba(seek_min, seek_sec, seek_sect);
+            gpu_fmv_hd_capture_stream_end(s_stream_generation);
             ++s_stream_generation;
             setloc_pending = 1;
             setloc_seek_far = (abs(current_lba - s_setloc_lba) > 16) ? 1 : 0;
@@ -2603,6 +2689,7 @@
                 * change then waits for the Stop completion IRQ never sees it and
                 * hangs: Tsumu Light's CD library retries Stop forever (~90-frame
                 * timeout) and never advances past its first content load. */
+        gpu_fmv_hd_capture_stream_end(s_stream_generation);
         stop_read_stream();
         stop_cdda_playback();
         xa_reset_decode();
@@ -2854,4 +2854,5 @@
         int lat = seek_complete_delay_cycles();
         response_push(stat_reg);
         set_irq(CDIRQ_ACK);
+        gpu_fmv_hd_capture_stream_end(s_stream_generation);
         ++s_stream_generation;
@@ -3285,6 +3372,7 @@
     s_source_fifo_rd = 0;
     s_source_fifo_end = 0;
     s_source_sector_unloaded = 0;
+    cdrom_source_provenance_reset_all();
     memset(last_sector_buffer, 0, sizeof(last_sector_buffer));
 
     /* Rematch re-calls cdrom_init; boot must see 1x until game entry again. */
@@ -3819,17 +3907,29 @@
     cdrom_advance(33868u);
 }
 
-static uint32_t cdrom_dma_read_internal(int padded) {
+static uint32_t cdrom_dma_read_internal(int padded, int *source_lba,
+                                             uint64_t *source_generation) {
     uint32_t val = 0;
     int got = 0;
+    if (source_lba) *source_lba = -1;
+    if (source_generation) *source_generation = 0;
     if (s_source_fifo_model) {
         /* Source data FIFO: up to four bytes, zeros past its end. */
         (void)padded;
+        const int start = s_source_fifo_rd;
+        int bytes_read = 0;
         for (int i = 0; i < 4; i++) {
             if (!source_fifo_has_data()) break;
             val |= (uint32_t)source_fifo_take() << (8 * i);
             got = 1;
+            ++bytes_read;
         }
+        /* A padded word crossing the real sector/payload end is ambiguous. */
+        if (got && start < s_source_fifo_tag_end &&
+            start + bytes_read <= s_source_fifo_tag_end) {
+            if (source_lba) *source_lba = s_source_fifo_lba;
+            if (source_generation) *source_generation = s_source_fifo_generation;
+        }
     } else if ((request_reg & CDROM_REQUEST_BFRD) && rb_available() &&
         (padded || RB_.pos + 4 <= RB_.size)) {
         int count=RB_.size-RB_.pos; if(count>4)count=4;
@@ -3836,6 +3936,8 @@
         memcpy(&val, RB_.data + RB_.pos, (size_t)count);
         RB_.pos += count;
         got = 1;
+        if (source_lba) *source_lba = s_data_fifo_source_lba;
+        if (source_generation) *source_generation = s_data_fifo_source_generation;
     }
     /* Per-word DMA data reads flood the CD trace ring (hundreds per sector) and
      * evict the command/IRQ/seek/play history we actually need to read the
@@ -3852,8 +3954,11 @@
     return val;
 }
 
-uint32_t cdrom_dma_read(void) {return cdrom_dma_read_internal(0);}
-uint32_t cdrom_dma_read_padded(void) {return cdrom_dma_read_internal(1);}
+uint32_t cdrom_dma_read(void) {return cdrom_dma_read_internal(0, NULL, NULL);}
+uint32_t cdrom_dma_read_padded(void) {return cdrom_dma_read_internal(1, NULL, NULL);}
+uint32_t cdrom_dma_read_with_source(int *lba, uint64_t *generation) {
+    return cdrom_dma_read_internal(0, lba, generation);
+}
 
 int cdrom_dma_ready(void) {
     if (s_source_fifo_model) return source_fifo_has_data();
@@ -4066,6 +4171,10 @@
     }
     slot->pos = slot->size;
     s_data_fifo = *slot;
+    s_sector_ring_source_lba[s_ring_write] = (int)last;
+    s_sector_ring_source_generation[s_ring_write] = s_stream_generation;
+    s_data_fifo_source_lba = (int)last;
+    s_data_fifo_source_generation = s_stream_generation;
     /* PsyQ consumes 12 header/subheader bytes before the 2048 user bytes in
      * whole-sector mode. Retain the ECC tail and BFRD latch just as that
      * transfer does; a later explicit BFRD can reload the retained sector. */
@@ -4489,7 +4598,12 @@
     /* Absolute host deadlines are not on the wire — rebuild from restored
      * relative read_delay (psx_cycle_count is resynced by the load caller). */
     cdrom_resync_deadlines_after_restore();
-    if(extra) return source_snapshot_parse(p+base_len,extra,1);
+    if (extra && !source_snapshot_parse(p+base_len,extra,1))
+        return 0;
+    /* Source LBA tags are host-only and intentionally not part of the
+     * save-state ABI. Restored FIFO bytes stay readable but untrusted. */
+    cdrom_source_provenance_reset_all();
+    if (extra) return 1;
     /* The snapshot wire predates the timed-lid helper. Reconstruct its short
      * host-side deadline from the saved hardware status instead of changing
      * the section size and invalidating existing save states. */
diff --git a/runtime/include/cdrom.h b/runtime/include/cdrom.h
--- a/runtime/include/cdrom.h
+++ b/runtime/include/cdrom.h
@@ -245,8 +245,10 @@
 void cdrom_tick(void);
 
 /* DMA channel 3 interface */
 uint32_t cdrom_dma_read(void);
+/* Optional exact source-sector provenance for CD DMA words. */
+uint32_t cdrom_dma_read_with_source(int *lba, uint64_t *stream_generation);
 /* Optional source-profile byte drain; unavailable bytes are zero. */
 uint32_t cdrom_dma_read_padded(void);
 int cdrom_dma_ready(void);
 uint32_t cdrom_dma_sector_word_count(void);

diff --git a/runtime/tests/test_cdrom_sector_fifo.c b/runtime/tests/test_cdrom_sector_fifo.c
--- a/runtime/tests/test_cdrom_sector_fifo.c
+++ b/runtime/tests/test_cdrom_sector_fifo.c
@@ -1,6 +1,15 @@
 /* Synthetic-sector integration tests for the actual CD controller. */
 #include "../src/cdrom.c"
 
+/* cdrom.c's optional FMV AAC provider is not part of this FIFO-only fixture. */
+int gpu_fmv_hd_decode_external_audio_sector(int lba, uint8_t file,
+    uint8_t channel, uint8_t coding, int16_t *pcm, uint32_t frames) {
+    (void)lba; (void)file; (void)channel; (void)coding; (void)pcm; (void)frames;
+    return 0;
+}
+void gpu_fmv_hd_capture_note_eof(uint64_t generation,int32_t end_lba){(void)generation;(void)end_lba;}
+void gpu_fmv_hd_capture_stream_end(uint64_t generation){(void)generation;}
+
 #define CHECK(x) do { if (!(x)) { fprintf(stderr, "FAIL line %d: %s\n", __LINE__, #x); exit(1); } } while (0)
 uint32_t i_stat, g_debug_current_func_addr, g_debug_last_store_pc;
 uint64_t s_frame_count, psx_cycle_count;
@@ -165,6 +174,17 @@
         CHECK(cdrom_dma_read() == lba * 0x01010101u);
     }
 }
+static void drain_tagged(unsigned lba, int words, uint64_t generation) {
+    for (int n = 0; n < words; n++) {
+        int source_lba = -1;
+        uint64_t source_generation = 0;
+        CHECK(cdrom_dma_ready());
+        CHECK(cdrom_dma_read_with_source(&source_lba, &source_generation) ==
+              lba * 0x01010101u);
+        CHECK(source_lba == (int)lba);
+        CHECK(source_generation == generation);
+    }
+}
 static void delayed_notification(void) {
     setup(); sector(); sector(); /* 100 announced, 101 pending */
     CHECK(pending_dataready && last_sector_lba == 101);
@@ -172,10 +192,11 @@
     psx_cycle_count += CDROM_PEND_PRESENT_DELAY;
     cdrom_advance(0); /* 101 becomes visible between BFRD and DMA */
     CHECK(irq_flag == CDIRQ_DATA_READY && !pending_dataready);
-    drain(100, 512);
+    const uint64_t generation = cdrom_get_stream_generation();
+    drain_tagged(100, 512, generation);
     CHECK(!cdrom_dma_ready());
     ack(); request();
-    drain(101, 512);
+    drain_tagged(101, 512, generation);
     CHECK(s_int1_lost == 0);
 }
 static void dma_continuation(void) {
@@ -190,10 +211,11 @@
 static void dma_arrival_mid_drain(void) {
     setup(); sector(); request();
     test_dma_active = 1;
-    drain(100, 17);
+    const uint64_t generation = cdrom_get_stream_generation();
+    drain_tagged(100, 17, generation);
     sector(); /* Decoder advances while the old FIFO still has unread bytes. */
-    drain(100, 495);
-    drain(101, 512);
+    drain_tagged(100, 495, generation);
+    drain_tagged(101, 512, generation);
     CHECK(!cdrom_dma_ready());
     CHECK(!pending_dataready && s_int1_lost == 0);
     test_dma_active = 0;
@@ -353,6 +375,25 @@
     CHECK(msf_to_lba(read_min,read_sec,read_sect)==150);
     free(wire);
 }
+static void snapshot_restore_invalidates_source_tags(void) {
+    setup(); sector(); request();
+    int lba = -1;
+    uint64_t generation = 0;
+    CHECK(cdrom_dma_ready());
+    CHECK(cdrom_dma_read_with_source(&lba, &generation) == 100u * 0x01010101u);
+    CHECK(lba == 100 && generation == cdrom_get_stream_generation());
+    const uint32_t size = cdrom_snapshot_bytes();
+    uint8_t *wire = malloc(size); CHECK(wire);
+    cdrom_snapshot_write(wire);
+    setup();
+    CHECK(cdrom_snapshot_read(wire, size));
+    CHECK(cdrom_dma_ready());
+    lba = 123; generation = 123;
+    CHECK(cdrom_dma_read_with_source(&lba, &generation) == 100u * 0x01010101u);
+    CHECK(lba == -1 && generation == 0);
+    free(wire);
+}
+
 static void snapshot_stream_identity(void) {
     setup();
     param_fifo[0]=0; param_fifo[1]=4; param_fifo[2]=0; param_count=3;
@@ -385,6 +426,7 @@
     request_rearms_retained_sector();
     snapshot_between_request_and_dma();
     snapshot_pending_deadline();
+    snapshot_restore_invalidates_source_tags();
     snapshot_stream_identity();
     disc_select_scope_tokens();
     puts("PASS: CD FIFO latching, pending IRQ, DMA continuation, and state compatibility");
diff --git a/runtime/include/psx_memory.h b/runtime/include/psx_memory.h
--- a/runtime/include/psx_memory.h
+++ b/runtime/include/psx_memory.h
@@ -52,7 +52,22 @@
  * 0x1F801000..0x1F80103C, RAM_SIZE (0x1F801060) and CACHE_CTRL (0xFFFE0130),
  * in that order. */
 #define PSX_MEMORY_CONTROL_WORDS 18u
-void memory_control_get(uint32_t out[PSX_MEMORY_CONTROL_WORDS]);
+void memory_control_get(uint32_t out[PSX_MEMORY_CONTROL_WORDS]);
+
+/* Host-only CD-sector provenance sidecar. It is opt-in and never enters the
+ * guest RAM image or savestate wire format. The DMA3 bridge will tag each
+ * successful word; every later RAM writer invalidates the overlapping word tag. */
+int  psx_fmv_provenance_capture_set_enabled(int enabled);
+int  psx_fmv_provenance_capture_enabled(void);
+void psx_fmv_provenance_clear(void);
+/* Physical RAM backing offset, not a KUSEG/KSEG virtual address. */
+void psx_fmv_provenance_invalidate_physical_range(uint32_t phys, uint32_t bytes);
+/* Address uses the same PSX address mapping as DMA. Invalid LBA/generation
+ * clears the tag; valid tags require lba >= 0 and generation != 0. */
+void psx_fmv_provenance_mark_cdrom_word(uint32_t address, int32_t lba,
+                                        uint64_t generation);
+int  psx_fmv_provenance_get_word(uint32_t address, int32_t *lba,
+                                 uint64_t *generation);
 void memory_control_set(const uint32_t in[PSX_MEMORY_CONTROL_WORDS]);
 /* Legacy replay observation only: guest RAM is never substituted or cleared. */
 void memory_note_game_entry(void);

diff --git a/runtime/src/memory.c b/runtime/src/memory.c
--- a/runtime/src/memory.c
+++ b/runtime/src/memory.c
@@ -47,8 +47,94 @@
 static int rp_mod_journal(uint8_t *base, uint32_t page_base, uint32_t off,
                           uint32_t width);
 
-static uint8_t ram[RAM_SIZE];
-static uint8_t scratchpad[SCRATCHPAD_SIZE];
+static uint8_t ram[RAM_SIZE];
+/* CD provenance is host-only state. Allocate it only in explicit capture mode. */
+#define PSX_FMV_TAG_WORDS (RAM_SIZE / 4u)
+static int32_t *s_fmv_tag_lba;
+static uint64_t *s_fmv_tag_generation;
+static uint8_t *s_fmv_tag_valid;
+static int s_fmv_capture_enabled;
+
+static int fmv_tag_word_index(uint32_t address, uint32_t *word_index) {
+    uint32_t offset;
+    if (!psx_ram_resolve(address, 4u, &offset) || (offset & 3u)) return 0;
+    if (word_index) *word_index = offset >> 2;
+    return 1;
+}
+
+void psx_fmv_provenance_clear(void) {
+    if (s_fmv_tag_valid)
+        memset(s_fmv_tag_valid, 0, PSX_FMV_TAG_WORDS);
+}
+
+int psx_fmv_provenance_capture_set_enabled(int enabled) {
+    if (!enabled) {
+        s_fmv_capture_enabled = 0;
+        psx_fmv_provenance_clear();
+        return 1;
+    }
+    if (!s_fmv_tag_lba || !s_fmv_tag_generation || !s_fmv_tag_valid) {
+        int32_t *lba = (int32_t *)calloc(PSX_FMV_TAG_WORDS, sizeof(*lba));
+        uint64_t *generation = (uint64_t *)calloc(PSX_FMV_TAG_WORDS,
+                                                   sizeof(*generation));
+        uint8_t *valid = (uint8_t *)calloc(PSX_FMV_TAG_WORDS, sizeof(*valid));
+        if (!lba || !generation || !valid) {
+            free(lba);
+            free(generation);
+            free(valid);
+            s_fmv_capture_enabled = 0;
+            return 0;
+        }
+        free(s_fmv_tag_lba);
+        free(s_fmv_tag_generation);
+        free(s_fmv_tag_valid);
+        s_fmv_tag_lba = lba;
+        s_fmv_tag_generation = generation;
+        s_fmv_tag_valid = valid;
+    }
+    psx_fmv_provenance_clear();
+    s_fmv_capture_enabled = 1;
+    return 1;
+}
+
+int psx_fmv_provenance_capture_enabled(void) {
+    return s_fmv_capture_enabled;
+}
+
+void psx_fmv_provenance_invalidate_physical_range(uint32_t phys,
+                                                   uint32_t bytes) {
+    if (!s_fmv_capture_enabled || !s_fmv_tag_valid || bytes == 0u ||
+        phys >= RAM_SIZE) return;
+    if (bytes > RAM_SIZE - phys) bytes = RAM_SIZE - phys;
+    uint32_t first = phys >> 2;
+    uint32_t last = (phys + bytes - 1u) >> 2;
+    memset(s_fmv_tag_valid + first, 0, (size_t)(last - first + 1u));
+}
+
+void psx_fmv_provenance_mark_cdrom_word(uint32_t address, int32_t lba,
+                                        uint64_t generation) {
+    uint32_t index;
+    if (!s_fmv_capture_enabled || !s_fmv_tag_valid) return;
+    if (!fmv_tag_word_index(address, &index)) return;
+    s_fmv_tag_valid[index] = 0;
+    if (lba < 0 || generation == 0u) return;
+    s_fmv_tag_lba[index] = lba;
+    s_fmv_tag_generation[index] = generation;
+    s_fmv_tag_valid[index] = 1;
+}
+
+int psx_fmv_provenance_get_word(uint32_t address, int32_t *lba,
+                                 uint64_t *generation) {
+    uint32_t index;
+    if (!s_fmv_capture_enabled || !s_fmv_tag_valid ||
+        !fmv_tag_word_index(address, &index) || !s_fmv_tag_valid[index])
+        return 0;
+    if (lba) *lba = s_fmv_tag_lba[index];
+    if (generation) *generation = s_fmv_tag_generation[index];
+    return 1;
+}
+
+static uint8_t scratchpad[SCRATCHPAD_SIZE];
 static uint8_t bios_rom[BIOS_ROM_SIZE];
 static uint8_t mod_memory[MOD_MEMORY_SIZE];
 static uint32_t mod_memory_used;
@@ -274,9 +360,10 @@
     if (out) memcpy(out, p, sizeof(*out));
     return 1;
 }
-void memory_clear_low_boot_scratch(void) {
-    memset(ram, 0, 0x10u);
-    psx_kernel_bless_note_range(0, 0x10u);
+void memory_clear_low_boot_scratch(void) {
+    memset(ram, 0, 0x10u);
+    psx_fmv_provenance_invalidate_physical_range(0u, 0x10u);
+    psx_kernel_bless_note_range(0, 0x10u);
 }
 
 /* ---- Dirty-page tracking for install-at-runtime code (CLAUDE.md Rule 18) ----
@@ -1514,8 +1601,9 @@
 
 void memory_init(const char* bios_path) {
     psx_ram_apply_size_request();
-    memset(ram, 0, sizeof(ram));
-    psx_icache_attach_ram(ram, RAM_LIVE);
+    memset(ram, 0, sizeof(ram));
+    psx_fmv_provenance_clear();
+    psx_icache_attach_ram(ram, RAM_LIVE);
     memset(s_low_ram_old, 0, sizeof(s_low_ram_old));
     s_low_ram_at_entry_valid = 0;
     memset(scratchpad, 0, sizeof(scratchpad));
@@ -2417,8 +2505,9 @@
         card_data_writes_check(phys, val, 4);
         dirty_ram_mark_kernel_write(phys);
         text_guard_note_write(phys, val, 4);
-        overlay_watch_note_write(phys, 4);
-#ifdef PSX_COSIM
+        overlay_watch_note_write(phys, 4);
+        psx_fmv_provenance_invalidate_physical_range(phys, 4u);
+#ifdef PSX_COSIM
         { extern void cosim_note_ram_write(uint32_t,uint32_t); cosim_note_ram_write(phys, 4); }
 #endif
         pgxp_untracked_store(phys);
@@ -2554,8 +2643,9 @@
         card_data_writes_check(phys, (uint32_t)val, 2);
         dirty_ram_mark_kernel_write(phys);
         text_guard_note_write(phys, (uint32_t)val, 2);
-        overlay_watch_note_write(phys, 2);
-#ifdef PSX_COSIM
+        overlay_watch_note_write(phys, 2);
+        psx_fmv_provenance_invalidate_physical_range(phys, 2u);
+#ifdef PSX_COSIM
         { extern void cosim_note_ram_write(uint32_t,uint32_t); cosim_note_ram_write(phys, 2); }
 #endif
         pgxp_untracked_store(phys);
@@ -3050,8 +3140,9 @@
         card_data_writes_check(phys, (uint32_t)val, 1);
         dirty_ram_mark_kernel_write(phys);
         text_guard_note_write(phys, (uint32_t)val, 1);
-        overlay_watch_note_write(phys, 1);
-#ifdef PSX_COSIM
+        overlay_watch_note_write(phys, 1);
+        psx_fmv_provenance_invalidate_physical_range(phys, 1u);
+#ifdef PSX_COSIM
         { extern void cosim_note_ram_write(uint32_t,uint32_t); cosim_note_ram_write(phys, 1); }
 #endif
         pgxp_untracked_store(phys);

diff --git a/runtime/src/boot_state.c b/runtime/src/boot_state.c
--- a/runtime/src/boot_state.c
+++ b/runtime/src/boot_state.c
@@ -862,8 +862,9 @@
         return dirty_ram_checkpoint_read(p, len);
     case BS_SEC_RAM:
         if (len != memory_get_ram_bytes()) return 0;
-        memcpy(memory_get_ram_ptr(), p, memory_get_ram_bytes());
-        {
+        memcpy(memory_get_ram_ptr(), p, memory_get_ram_bytes());
+        psx_fmv_provenance_clear(); /* Restored RAM has no trusted CD DMA history. */
+        {
             extern void psx_kernel_bless_note_range(uint32_t phys, uint32_t l);
             psx_kernel_bless_note_range(0, memory_get_ram_bytes());
         }

diff --git a/runtime/src/render_pass.c b/runtime/src/render_pass.c
--- a/runtime/src/render_pass.c
+++ b/runtime/src/render_pass.c
@@ -705,8 +705,9 @@
     interrupts_set_cycles_since_vblank(s_ck.csv);
     i_stat = s_ck.i_stat;
     i_mask = s_ck.i_mask;
-    memcpy(memory_get_ram_ptr(), s_ram_copy, s_ck.ram_bytes);
-    {
+    memcpy(memory_get_ram_ptr(), s_ram_copy, s_ck.ram_bytes);
+    psx_fmv_provenance_invalidate_physical_range(0u, s_ck.ram_bytes);
+    {
         extern void psx_kernel_bless_note_range(uint32_t phys, uint32_t len);
         psx_kernel_bless_note_range(0, s_ck.ram_bytes);
     }

diff --git a/runtime/src/overlay_loader.c b/runtime/src/overlay_loader.c
--- a/runtime/src/overlay_loader.c
+++ b/runtime/src/overlay_loader.c
@@ -4992,8 +4992,9 @@
     memcpy(s_spadI, spad, SHADOW_SPAD_SIZE);
 
     *cpu = cpu0;
-    memcpy(ram,  s_ram0,  SHADOW_RAM_SIZE);
-    psx_kernel_bless_note_range(0u, SHADOW_RAM_SIZE);   /* raw RAM write */
+    memcpy(ram,  s_ram0,  SHADOW_RAM_SIZE);
+    psx_fmv_provenance_invalidate_physical_range(0u, SHADOW_RAM_SIZE);
+    psx_kernel_bless_note_range(0u, SHADOW_RAM_SIZE);   /* raw RAM write */
     memcpy(spad, s_spad0, SHADOW_SPAD_SIZE);
     uint32_t stop_ra = cpu->gpr[31];   /* entry $ra = the function's return point */
     /* Arm the own-interior native route for the NATIVE pass only (see
@@ -5100,8 +5101,9 @@
      * A bail raised by the shadow run must never leak into live execution (a
      * spurious in-progress unwind wedges the guest). */
     *cpu = cpuI;
-    memcpy(ram,  s_ramI,  SHADOW_RAM_SIZE);
-    psx_kernel_bless_note_range(0u, SHADOW_RAM_SIZE);   /* raw RAM write */
+    memcpy(ram,  s_ramI,  SHADOW_RAM_SIZE);
+    psx_fmv_provenance_invalidate_physical_range(0u, SHADOW_RAM_SIZE);
+    psx_kernel_bless_note_range(0u, SHADOW_RAM_SIZE);   /* raw RAM write */
     memcpy(spad, s_spadI, SHADOW_SPAD_SIZE);
     g_psx_call_bail = 0;
     s_native_exec  = sv;

diff --git a/runtime/src/text_xlate.cpp b/runtime/src/text_xlate.cpp
--- a/runtime/src/text_xlate.cpp
+++ b/runtime/src/text_xlate.cpp
@@ -54,7 +54,7 @@
 }
 inline void gwb(uint8_t* ram, uint32_t va, uint8_t v) {
     uint32_t pa;
-    if (ram_fold(va, &pa)) { ram[pa] = v; psx_kernel_bless_note_range(pa, 1u); }
+    if (ram_fold(va, &pa)) { ram[pa] = v; psx_fmv_provenance_invalidate_physical_range(pa, 1u); psx_kernel_bless_note_range(pa, 1u); }
 }
 inline bool va_in_ram(uint32_t va) { uint32_t pa; return ram_fold(va, &pa); }
 // Bless a just-written patch region into the text-image guard (see the extern

diff --git a/runtime/tests/test_psx_ram_runtime_map.c b/runtime/tests/test_psx_ram_runtime_map.c
--- a/runtime/tests/test_psx_ram_runtime_map.c
+++ b/runtime/tests/test_psx_ram_runtime_map.c
@@ -195,7 +195,63 @@
 }
 
 /* ---- 4. savestates ---------------------------------------------------- */
-static void fill_cpu(CPUState *cpu, uint32_t salt) {
+static void check_fmv_source_tags(int expanded) {
+    int32_t lba = -1;
+    uint64_t generation = 0;
+    check(psx_fmv_provenance_capture_set_enabled(1),
+          "CD provenance sidecar allocates only on opt-in");
+    if (!psx_fmv_provenance_capture_enabled()) return;
+    psx_fmv_provenance_clear();
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 100, 7u);
+    check(psx_fmv_provenance_get_word(0x00001000u, &lba, &generation) &&
+              lba == 100 && generation == 7u,
+          "CD source tag is visible through KUSEG alias");
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 101, 7u);
+    psx_write_half(0x80001002u, 0x1234u);
+    check(!psx_fmv_provenance_get_word(0x80001000u, &lba, &generation),
+          "halfword CPU write invalidates overlapping CD word");
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 102, 7u);
+    psx_write_byte(0x80001003u, 0x56u);
+    check(!psx_fmv_provenance_get_word(0x80001000u, &lba, &generation),
+          "byte CPU write invalidates overlapping CD word");
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 103, 7u);
+    psx_fmv_provenance_mark_cdrom_word(0x80001004u, 104, 7u);
+    psx_write_half(0x80001000u, 0xABCDu);
+    check(!psx_fmv_provenance_get_word(0x80001000u, &lba, &generation),
+          "overlapping halfword write clears source tag");
+    check(psx_fmv_provenance_get_word(0x80001004u, &lba, &generation) &&
+              lba == 104 && generation == 7u,
+          "neighbouring CD tag survives a non-overlapping write");
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 105, 7u);
+    psx_write_word(0x80001000u, 0xCAFEBABEu);
+    check(!psx_fmv_provenance_get_word(0x80001000u, &lba, &generation),
+          "word CPU write invalidates CD source tag");
+    psx_fmv_provenance_mark_cdrom_word(0x80601000u, 106, 7u);
+    if (expanded) {
+        check(psx_fmv_provenance_get_word(0x80601000u, &lba, &generation) &&
+                  lba == 106 && !psx_fmv_provenance_get_word(0x80001000u, NULL, NULL),
+              "8 MiB source tag stays in the unique high bank");
+    } else {
+        check(psx_fmv_provenance_get_word(0x80001000u, &lba, &generation) &&
+                  lba == 106,
+              "retail source tag folds through the 2 MiB mirror");
+    }
+    psx_fmv_provenance_mark_cdrom_word(0x80002000u, 107, 7u);
+    psx_fmv_provenance_invalidate_physical_range(0x2000u, 1u);
+    check(!psx_fmv_provenance_get_word(0x80002000u, &lba, &generation),
+          "raw byte-range invalidation clears a whole tagged word");
+    psx_fmv_provenance_clear();
+    check(!psx_fmv_provenance_get_word(0x80601000u, &lba, &generation),
+          "savestate-style clear invalidates all sidecar tags");
+    check(psx_fmv_provenance_capture_set_enabled(0) &&
+              !psx_fmv_provenance_capture_enabled(),
+          "provenance capture can be disabled cleanly");
+    psx_fmv_provenance_mark_cdrom_word(0x80001000u, 108, 7u);
+    check(!psx_fmv_provenance_get_word(0x80001000u, &lba, &generation),
+          "disabled capture never records tags");
+}
+
+static void fill_cpu(CPUState *cpu, uint32_t salt) {
     memset(cpu, 0, sizeof *cpu);
     for (int i = 0; i < 32; i++) cpu->gpr[i] = 0x1000u * (uint32_t)i + salt;
     cpu->pc = 0x80010000u + salt;
@@ -323,8 +379,9 @@
         set_geometry(expanded);
         check_guest_access(expanded);
         check_peek(expanded);
-        check_dma(expanded);
-    }
+        check_dma(expanded);
+        check_fmv_source_tags(expanded);
+    }
     check_savestates();
 
     if (failures == 0) printf("PASS  psx_ram_runtime_map (2 and 8 MiB, real memory/DMA/savestate paths)\n");
diff --git a/runtime/src/dma.c b/runtime/src/dma.c
--- a/runtime/src/dma.c
+++ b/runtime/src/dma.c
@@ -667,6 +667,8 @@
      * DMA-sourced so write-provenance tags these writes with ch1 + the kick PC
      * (ch0 only reads RAM, so it needs no marking). Mirrors the CDROM async. */
     int mdec_writes_ram = (ch == 1);
+    const int capture_source_tags =
+        (ch == 0) && psx_fmv_provenance_capture_enabled();
     if (mdec_writes_ram) {
         g_dma_exec_depth++;
         g_dma_cur_ch = 1; g_dma_cur_bcr = channels[1].bcr;
@@ -675,7 +677,7 @@
     /* Contiguous +4 ch0 (RAM→MDEC): feed via LE burst helper. Guest halfwords
      * + decode triggers match the per-word loop; wraps / decrementing MADR
      * and ch1 (needs psx_write_word watchers) stay on the word path. */
-    if (ch == 0 && addr_step == 4) {
+    if (ch == 0 && addr_step == 4 && !capture_source_tags) {
         extern uint8_t *memory_get_ram_ptr(void);
         uint8_t *ram = memory_get_ram_ptr();
         while (a->remaining_words > 0 && words_budget > 0) {
@@ -697,7 +699,15 @@
         while (a->remaining_words > 0 && words_budget > 0) {
             if (ch == 0) {
                 if (!mdec_dma_write_ready()) break;
-                mdec_dma_write_word(psx_read_word(addr));
+                uint32_t value = psx_read_word(addr);
+                if (capture_source_tags) {
+                    MDECInputSourceTag source = { -1, 0, 0 };
+                    source.valid = (uint8_t)psx_fmv_provenance_get_word(
+                        addr, &source.lba, &source.stream_generation);
+                    mdec_dma_write_word_with_source(value, &source);
+                } else {
+                    mdec_dma_write_word(value);
+                }
             } else {
                 if (!mdec_dma_read_ready()) break;
                 g_dma_cur_madr = addr;
@@ -731,9 +741,11 @@
     int32_t addr_step = step ? -4 : 4;
 
     if (direction != 0) {
+        const int capture_source_tags = psx_fmv_provenance_capture_enabled();
         mdec_debug_dma_in_start(addr, total_words);
         if (addr_step == 4 && total_words > 0 &&
-            addr + total_words * 4u <= psx_ram_live_bytes()) {
+            addr + total_words * 4u <= psx_ram_live_bytes() &&
+            !capture_source_tags) {
             extern uint8_t *memory_get_ram_ptr(void);
             uint32_t got = mdec_dma_write_words(
                 (const uint32_t *)(memory_get_ram_ptr() + addr), total_words);
@@ -745,7 +757,15 @@
             }
         } else {
             for (uint32_t i = 0; i < total_words; i++) {
-                mdec_dma_write_word(psx_read_word(addr));
+                uint32_t value = psx_read_word(addr);
+                if (capture_source_tags) {
+                    MDECInputSourceTag source = { -1, 0, 0 };
+                    source.valid = (uint8_t)psx_fmv_provenance_get_word(
+                        addr, &source.lba, &source.stream_generation);
+                    mdec_dma_write_word_with_source(value, &source);
+                } else {
+                    mdec_dma_write_word(value);
+                }
                 addr = DMA_RAM_ADDR((addr + addr_step));
             }
         }
@@ -1449,10 +1469,18 @@
                     bytes = psx_ram_live_bytes() - addr;
                 overlay_capture_before_dma(addr, bytes);
             }
+            const int capture_source_tags = psx_fmv_provenance_capture_enabled();
             while (a->remaining_words > 0 && words_budget > 0 && cdrom_dma_ready()) {
-                uint32_t word = cdrom_dma_read();
+                int source_lba = -1;
+                uint64_t source_generation = 0;
+                uint32_t word = capture_source_tags
+                    ? cdrom_dma_read_with_source(&source_lba, &source_generation)
+                    : cdrom_dma_read();
                 g_dma_cur_madr = addr;
                 psx_write_word(addr, word);
+                if (capture_source_tags)
+                    psx_fmv_provenance_mark_cdrom_word(
+                        addr, source_lba, source_generation);
                 record_cdrom_dma_word(word);
                 dirty_ram_mark_executable_range(addr, 4);
                 addr = DMA_RAM_ADDR((addr + addr_step));
