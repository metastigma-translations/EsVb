#!/usr/bin/env python3
"""Install the guarded Vulkan HD-texture resolver layer into the pinned runtime.

This is a source patch, not a second texture-pack implementation. It reuses
GpuHdTextureImage/gpu_hd_textures_acquire_draw() and leaves the OpenGL path
untouched. Each cached Vulkan image owns a descriptor slot; eviction flushes
and waits before the slot or image is reused.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

EXPECTED_FRAMEWORK_REVISION = "b55dd44151ba76cc5c2d8ba8ee32cec34e527300"
PATCH_NAME = "EsVb Vulkan HD texture resolver"
TARGETS = (
    "runtime/src/gpu_vk_renderer.c",
    "runtime/shaders/geo_tex.vert",
    "runtime/shaders/geo_tex.frag",
    "mods/builtin/packages/psx.enhancement.hd-textures/1.0.0/manifest.toml",
    "docs/HD_TEXTURE_PACKS.md",
)
CACHE_MARKER = "ESVB_VULKAN_HD_TEXTURE_RESOLVER_V1"

RENDERER_INCLUDE = '#include "gpu_vk_renderer.h"\n'
RENDERER_GLOBALS = '''static VkDescriptorSet s_ds_tex;
/* HD replacements use one immutable image/descriptor per cache entry. The
 * fallback image is permanently shader-readable, including native-only draws. */
#define VK_HD_CACHE_MAX 64
#define VK_HD_CACHE_BUDGET (128u * 1024u * 1024u)
typedef struct {
    uint64_t key, generation, last_used;
    VkImage image;
    VkDeviceMemory memory;
    VkImageView view;
    VkImageLayout layout;
    uint32_t width, height;
    size_t bytes;
    int valid;
} VkHdCacheEntry;
static VkHdCacheEntry s_hd_cache[VK_HD_CACHE_MAX];
static VkDescriptorSet s_hd_desc[VK_HD_CACHE_MAX];
static VkDescriptorSet s_tb_desc;
static VkImage s_hd_fallback_img;
static VkDeviceMemory s_hd_fallback_mem;
static VkImageView s_hd_fallback_view;
static VkImageLayout s_hd_fallback_layout = VK_IMAGE_LAYOUT_UNDEFINED;
static VkSampler s_hd_samp;
static size_t s_hd_cache_bytes;
static uint64_t s_hd_cache_clock, s_hd_cache_generation;
static int s_hd_cache_generation_valid;
static void vk_hd_cache_destroy_all(void);
'''

RENDERER_CACHE_HELPERS = r'''
/* ---- Vulkan HD replacement image cache --------------------------------- */
static void vk_hd_cache_bind(int slot, VkImageView view) {
    VkDescriptorImageInfo info = {
        s_hd_samp, view ? view : s_hd_fallback_view,
        VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL
    };
    VkWriteDescriptorSet write = { VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET };
    write.dstSet = s_hd_desc[slot];
    write.dstBinding = 1;
    write.descriptorCount = 1;
    write.descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER;
    write.pImageInfo = &info;
    p_vkUpdateDescriptorSets(s_dev, 1, &write, 0, NULL);
}

static void vk_hd_cache_destroy_slot(int slot, int reset_descriptor) {
    VkHdCacheEntry *entry = &s_hd_cache[slot];
    if (reset_descriptor && s_hd_desc[slot])
        vk_hd_cache_bind(slot, s_hd_fallback_view);
    if (entry->view) p_vkDestroyImageView(s_dev, entry->view, NULL);
    if (entry->image) p_vkDestroyImage(s_dev, entry->image, NULL);
    if (entry->memory) p_vkFreeMemory(s_dev, entry->memory, NULL);
    if (entry->valid && s_hd_cache_bytes >= entry->bytes)
        s_hd_cache_bytes -= entry->bytes;
    memset(entry, 0, sizeof(*entry));
}

/* Shutdown is called after queue/device idle. Open, unsubmitted textured
 * vertices are discarded with the renderer; no cached image remains in flight. */
static void vk_hd_cache_destroy_all(void) {
    for (int i = 0; i < VK_HD_CACHE_MAX; ++i)
        vk_hd_cache_destroy_slot(i, 0);
    s_hd_cache_bytes = 0;
    s_hd_cache_generation = 0;
    s_hd_cache_generation_valid = 0;
    s_hd_cache_clock = 0;
    s_tb_desc = s_ds_tex;
}

static void vk_hd_cache_reset_generation(uint64_t generation) {
    if (s_hd_cache_generation_valid && s_hd_cache_generation == generation) return;
    if (s_hd_cache_generation_valid) {
        flush_tex_batch();
        gpu_sync();
        for (int i = 0; i < VK_HD_CACHE_MAX; ++i)
            vk_hd_cache_destroy_slot(i, 1);
    }
    s_hd_cache_generation = generation;
    s_hd_cache_generation_valid = 1;
}

/* Return a descriptor for an already-decoded CPU image. Uploads share the
 * renderer's ordered work command buffer; staging memory is retired at gpu_sync.
 * Reuse is immutable and keyed by the resolver's content key + generation. */
static int vk_hd_cache_get(const GpuHdTextureImage *source,
                           VkDescriptorSet *descriptor) {
    if (!source || !descriptor || !source->rgba ||
        source->width == 0 || source->height == 0 ||
        source->source_width == 0 || source->source_height == 0 ||
        source->stride < source->width * 4u ||
        source->width > 8192u || source->height > 8192u)
        return 0;

    const size_t row_bytes = (size_t)source->width * 4u;
    if ((size_t)source->height > SIZE_MAX / row_bytes) return 0;
    const size_t bytes = row_bytes * (size_t)source->height;
    if (bytes == 0 || bytes > VK_HD_CACHE_BUDGET) return 0;

    vk_hd_cache_reset_generation(source->generation);
    for (int i = 0; i < VK_HD_CACHE_MAX; ++i) {
        VkHdCacheEntry *entry = &s_hd_cache[i];
        if (entry->valid && entry->key == source->cache_key &&
            entry->generation == source->generation &&
            entry->width == source->width && entry->height == source->height) {
            entry->last_used = ++s_hd_cache_clock;
            *descriptor = s_hd_desc[i];
            return 1;
        }
    }

    int slot = -1;
    for (int i = 0; i < VK_HD_CACHE_MAX; ++i) {
        if (!s_hd_cache[i].valid) { slot = i; break; }
    }
    if (slot < 0 || s_hd_cache_bytes + bytes > VK_HD_CACHE_BUDGET) {
        /* Any selected victim may still be referenced by an earlier batch.
         * Flush once, then evict least-recently-used entries until both a slot
         * and the byte budget are available. */
        flush_tex_batch();
        gpu_sync();
        while (slot < 0 || s_hd_cache_bytes + bytes > VK_HD_CACHE_BUDGET) {
            uint64_t oldest = UINT64_MAX;
            int victim = -1;
            for (int i = 0; i < VK_HD_CACHE_MAX; ++i) {
                if (s_hd_cache[i].valid && s_hd_cache[i].last_used < oldest) {
                    oldest = s_hd_cache[i].last_used;
                    victim = i;
                }
            }
            if (victim < 0) return 0;
            vk_hd_cache_destroy_slot(victim, 1);
            if (slot < 0) slot = victim;
        }
    }

    VkHdCacheEntry *entry = &s_hd_cache[slot];
    if (!make_image(VK_FORMAT_R8G8B8A8_UNORM, (int)source->width,
                    (int)source->height,
                    VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,
                    VK_IMAGE_ASPECT_COLOR_BIT,
                    &entry->image, &entry->memory, &entry->view)) {
        vk_hd_cache_destroy_slot(slot, 1);
        return 0;
    }

    VkBuffer staging = VK_NULL_HANDLE;
    VkDeviceMemory staging_memory = VK_NULL_HANDLE;
    void *staging_map = NULL;
    if (!make_staging((VkDeviceSize)bytes, &staging, &staging_memory, &staging_map)) {
        vk_hd_cache_destroy_slot(slot, 1);
        return 0;
    }
    for (uint32_t y = 0; y < source->height; ++y) {
        memcpy((uint8_t *)staging_map + (size_t)y * row_bytes,
               source->rgba + (size_t)y * source->stride, row_bytes);
    }

    VkCommandBuffer cb = begin_oneshot();
    if (!cb) {
        free_staging(staging, staging_memory);
        vk_hd_cache_destroy_slot(slot, 1);
        return 0;
    }
    entry->layout = VK_IMAGE_LAYOUT_UNDEFINED;
    img_to(cb, entry->image, &entry->layout, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);
    VkBufferImageCopy copy = {0};
    copy.imageSubresource.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT;
    copy.imageSubresource.layerCount = 1;
    copy.imageExtent.width = source->width;
    copy.imageExtent.height = source->height;
    copy.imageExtent.depth = 1;
    p_vkCmdCopyBufferToImage(cb, staging, entry->image,
                             VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, 1, &copy);
    img_to(cb, entry->image, &entry->layout, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
    end_oneshot(cb);
    defer_staging(staging, staging_memory);

    entry->key = source->cache_key;
    entry->generation = source->generation;
    entry->last_used = ++s_hd_cache_clock;
    entry->width = source->width;
    entry->height = source->height;
    entry->bytes = bytes;
    entry->valid = 1;
    s_hd_cache_bytes += bytes;
    vk_hd_cache_bind(slot, entry->view);
    *descriptor = s_hd_desc[slot];
    return 1;
}
'''

VERTEX_SHADER_ATTRS = '''layout(location = 8) in float a_q;
/* HD source origin/extent in native page coordinates and alpha interpretation. */
layout(location = 9) in vec4  a_hd_source;
layout(location = 10) in float a_hd_mode;
'''
VERTEX_SHADER_OUTPUTS = '''layout(location = 8) flat   out int  v_persp;
layout(location = 9) flat   out vec4 v_hd_source;
layout(location = 10) flat  out int  v_hd_mode;
'''
VERTEX_SHADER_ASSIGN = '''    v_limits = ivec4(floor(a_limits + 0.5));
    v_hd_source = a_hd_source;
    v_hd_mode = int(a_hd_mode + 0.5);
'''

FRAGMENT_HD_HELPER = r'''vec4 hd_texel(vec2 uv) {
    ivec2 p = ivec2(floor(uv));
    vec2 f = fract(uv);
    p &= ivec2(255);
    if ((pc.u_twin.x | pc.u_twin.y) != 0) {
        p = (p & ~(pc.u_twin.xy * 8)) | ((pc.u_twin.zw & pc.u_twin.xy) * 8);
    } else {
        ivec2 q = clamp(p, v_limits.xy, v_limits.zw);
        f = vec2(q.x > p.x ? 0.0 : (q.x < p.x ? 0.999 : f.x),
                 q.y > p.y ? 0.0 : (q.y < p.y ? 0.999 : f.y));
        p = q;
    }
    vec2 t = (vec2(p) + f - v_hd_source.xy) / v_hd_source.zw;
    ivec2 size = textureSize(u_hd_texture, 0);
    ivec2 at = clamp(ivec2(floor(t * vec2(size))),
                     ivec2(0), size - ivec2(1));
    return texelFetch(u_hd_texture, at, 0);
}
vec4 hd_texel_filtered(vec2 uv, vec2 dx, vec2 dy) {
    if ((pc.u_twin.x | pc.u_twin.y) != 0 ||
        any(lessThan(uv, vec2(0.0))) || any(greaterThanEqual(uv, vec2(256.0))))
        return hd_texel(uv);
    vec2 size = vec2(textureSize(u_hd_texture, 0));
    vec2 lo = (vec2(v_limits.xy) - v_hd_source.xy) / v_hd_source.zw + 0.5 / size;
    vec2 hi = (vec2(v_limits.zw) + 1.0 - v_hd_source.xy) / v_hd_source.zw - 0.5 / size;
    vec2 t = clamp((uv - v_hd_source.xy) / v_hd_source.zw, lo, max(lo, hi));
    return textureGrad(u_hd_texture, t, dx / v_hd_source.zw, dy / v_hd_source.zw);
}
'''

FRAGMENT_HD_BRANCH = r'''    if (v_hd_mode == 5) {
        /* Indexed Beetle replacements store live CLUT indices in red. Resolve
         * every tap through the current palette; index data must never be
         * bilinearly interpolated. This is the OpenGL renderer's 1..4 tap
         * footprint, preserving coverage and STP classification. */
        vec2 dx = dFdx(uv), dy = dFdy(uv);
        vec2 scale = vec2(textureSize(u_hd_texture, 0)) / v_hd_source.zw;
        vec2 fx = abs(dx) * scale, fy = abs(dy) * scale;
        int n = clamp(int(ceil(max(max(fx.x + fy.x, fx.y + fy.y), 1.0))), 1, 4);
        vec3 sum = vec3(0.0);
        int hit = 0;
        stp = 0;
        for (int j = 0; j < n; ++j) for (int i = 0; i < n; ++i) {
            vec2 offset = dx * ((float(i) + 0.5) / float(n) - 0.5)
                        + dy * ((float(j) + 0.5) / float(n) - 0.5);
            vec4 indexed = hd_texel(uv + offset);
            int raw = indexed.a < 0.5 ? 0
                : vram_at(v_clut.x + int(indexed.r * 255.0 + 0.5), v_clut.y);
            if (raw != 0) {
                sum += col5(raw);
                if (hit == 0) stp = (raw >> 15) & 1;
                ++hit;
            }
        }
        if (hit * 2 < n * n) discard;
        rgb = sum / float(hit);
    } else if (v_hd_mode != 0) {
        int filter_mode = pc.u_filter & 15;
        vec4 hd = filter_mode == 0 ? hd_texel(uv)
                                   : hd_texel_filtered(uv, dFdx(uv), dFdy(uv));
        rgb = hd.rgb;
        if (v_hd_mode == 1) {
            /* Beetle replacement alpha owns coverage; native STP owns blending. */
            if (hd.a == 0.0) discard;
            int native = fetch_texel(int(floor(uv.x)), int(floor(uv.y)));
            stp = (native >> 15) & 1;
        } else if (v_hd_mode == 2) {
            if (hd.a < 128.0 / 255.0) discard;
            stp = 0;
        } else if (v_hd_mode == 4) {
            if (hd.a == 0.0) discard;
            stp = hd.a < 1.0 ? 1 : 0;
        } else {
            /* Duck ST-alpha mode: alpha classifies STP, not opacity alone. */
            stp = hd.a <= 242.0 / 255.0 ? 1 : 0;
            if (all(equal(hd, vec4(0.0))) ||
                (stp == 0 && all(equal(hd.rgb, vec3(0.0))))) discard;
        }
    } else if (pc.u_filter == 0) {
'''

RENDERER_APPEND_HD = '''        vp[18] = s_pq_valid ? s_pq[i] : 0.0f;   /* a_q; 0 = affine */
        vp[19] = hd_source[0]; vp[20] = hd_source[1];
        vp[21] = hd_source[2]; vp[22] = hd_source[3];
        vp[23] = hd_mode;
'''

def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        text=True, encoding="utf-8", errors="replace",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout).strip())
    return result

def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: expected one anchor, found {count}")
    return text.replace(old, new, 1)

def patch_vertex_shader(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text = replace_once(
        text,
        "layout(location = 8) in float a_q;\n",
        VERTEX_SHADER_ATTRS,
        "vertex shader input anchors",
    )
    text = replace_once(
        text,
        "layout(location = 8) flat   out int  v_persp;\n",
        VERTEX_SHADER_OUTPUTS,
        "vertex shader output anchors",
    )
    text = replace_once(
        text,
        "    v_limits = ivec4(floor(a_limits + 0.5));\n",
        VERTEX_SHADER_ASSIGN,
        "vertex shader varying assignment",
    )
    if text != original:
        path.write_text(text, encoding="utf-8", newline="")
        return True
    return False

def patch_fragment_shader(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text = replace_once(
        text,
        "layout(location = 8) flat   in int  v_persp;  /* 1 = use v_uv_p, else affine */\n",
        "layout(location = 8) flat   in int  v_persp;  /* 1 = use v_uv_p, else affine */\n"
        "layout(location = 9) flat   in vec4 v_hd_source;\n"
        "layout(location = 10) flat  in int  v_hd_mode;\n",
        "fragment shader varyings",
    )
    text = replace_once(
        text,
        "layout(set = 0, binding = 0) uniform usampler2D u_vram;\n",
        "layout(set = 0, binding = 0) uniform usampler2D u_vram;\n"
        "layout(set = 0, binding = 1) uniform sampler2D u_hd_texture;\n",
        "fragment shader descriptor",
    )
    text = replace_once(
        text,
        "vec3 col5(int raw) {\n"
        "    return vec3(float(raw & 31), float((raw >> 5) & 31), float((raw >> 10) & 31)) / 31.0;\n"
        "}\n",
        "vec3 col5(int raw) {\n"
        "    return vec3(float(raw & 31), float((raw >> 5) & 31), float((raw >> 10) & 31)) / 31.0;\n"
        "}\n" + FRAGMENT_HD_HELPER,
        "fragment shader HD sampling helper",
    )
    text = replace_once(
        text,
        "    if (pc.u_filter == 0) {\n",
        FRAGMENT_HD_BRANCH,
        "fragment shader HD branch",
    )
    if text != original:
        path.write_text(text, encoding="utf-8", newline="")
        return True
    return False

def patch_renderer(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text = replace_once(
        text,
        RENDERER_INCLUDE,
        RENDERER_INCLUDE + '#include "gpu_hd_textures.h"\n',
        "Vulkan HD API include",
    )
    text = replace_once(
        text,
        "static VkDescriptorSet s_ds_tex;\nstatic VkDescriptorSet s_ds_pack;\n",
        RENDERER_GLOBALS + "static VkDescriptorSet s_ds_pack;\n",
        "Vulkan HD cache state",
    )
    text = replace_once(
        text,
        "/* Textured batch: 19 floats/vert (pos,uv,col,tpage,clut,depth,raw,limits,q).\n"
        " * q is the perspective weight ([video] perspective_texturing); 0 = affine,\n"
        " * which the vertex shader turns into w == 1.0 — the faithful default. */\n"
        "#define TEXV 19\n",
        "/* Textured batch: native PS1 attributes plus HD source origin/extent and mode. */\n"
        "#define TEXV 24\n",
        "Vulkan HD vertex stride",
    )
    # The descriptor for the open texture batch is tracked separately so a
    # batch never mixes two different HD images.
    text = replace_once(
        text,
        "    VkVertexInputAttributeDescription attrs[9]; uint32_t nattr;\n",
        "    VkVertexInputAttributeDescription attrs[11]; uint32_t nattr;\n",
        "Vulkan HD vertex attribute array",
    )
    text = replace_once(
        text,
        "        attrs[8] = (VkVertexInputAttributeDescription){ 8, 0, VK_FORMAT_R32_SFLOAT, 72 };  /* a_q */\n"
        "        nattr = 9;\n",
        "        attrs[8] = (VkVertexInputAttributeDescription){ 8, 0, VK_FORMAT_R32_SFLOAT, 72 };  /* a_q */\n"
        "        attrs[9] = (VkVertexInputAttributeDescription){ 9, 0, VK_FORMAT_R32G32B32A32_SFLOAT, 76 };\n"
        "        attrs[10] = (VkVertexInputAttributeDescription){ 10, 0, VK_FORMAT_R32_SFLOAT, 92 };\n"
        "        nattr = 11;\n",
        "Vulkan HD vertex attributes",
    )
    text = replace_once(
        text,
        "    if (p_vkCreateSampler(s_dev, &sci, NULL, &s_samp) != VK_SUCCESS) return vk_die(\"sampler failed\");\n",
        "    if (p_vkCreateSampler(s_dev, &sci, NULL, &s_samp) != VK_SUCCESS) return vk_die(\"sampler failed\");\n"
        "    VkSamplerCreateInfo hd_sci = sci;\n"
        "    hd_sci.magFilter = hd_sci.minFilter = VK_FILTER_LINEAR;\n"
        "    hd_sci.maxLod = 0.0f;\n"
        "    if (p_vkCreateSampler(s_dev, &hd_sci, NULL, &s_hd_samp) != VK_SUCCESS) return vk_die(\"HD sampler failed\");\n"
        "\n"
        "    /* Permanent transparent fallback keeps binding 1 valid for native draws. */\n"
        "    if (!make_image(VK_FORMAT_R8G8B8A8_UNORM, 1, 1,\n"
        "                    VK_IMAGE_USAGE_SAMPLED_BIT | VK_IMAGE_USAGE_TRANSFER_DST_BIT,\n"
        "                    VK_IMAGE_ASPECT_COLOR_BIT, &s_hd_fallback_img,\n"
        "                    &s_hd_fallback_mem, &s_hd_fallback_view)) return 0;\n"
        "    {\n"
        "        VkCommandBuffer cb = begin_oneshot();\n"
        "        img_to(cb, s_hd_fallback_img, &s_hd_fallback_layout, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);\n"
        "        VkClearColorValue transparent = {{0, 0, 0, 0}};\n"
        "        VkImageSubresourceRange range = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1 };\n"
        "        p_vkCmdClearColorImage(cb, s_hd_fallback_img, VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,\n"
        "                               &transparent, 1, &range);\n"
        "        img_to(cb, s_hd_fallback_img, &s_hd_fallback_layout, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);\n"
        "        end_oneshot(cb);\n"
        "    }\n",
        "Vulkan HD fallback image",
    )
    text = replace_once(
        text,
        "        VkDescriptorSetLayoutBinding b = { 0, VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 1,\n"
        "                                           VK_SHADER_STAGE_FRAGMENT_BIT, NULL };\n"
        "        VkDescriptorSetLayoutCreateInfo ci = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO };\n"
        "        ci.bindingCount = 1; ci.pBindings = &b;\n"
        "        if (p_vkCreateDescriptorSetLayout(s_dev, &ci, NULL, &s_dsl_tex) != VK_SUCCESS) return vk_die(\"dsl tex\");\n"
        "        if (p_vkCreateDescriptorSetLayout(s_dev, &ci, NULL, &s_dsl_blit) != VK_SUCCESS) return vk_die(\"dsl blit\");\n",
        "        VkDescriptorSetLayoutBinding b[2] = {\n"
        "            { 0, VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 1, VK_SHADER_STAGE_FRAGMENT_BIT, NULL },\n"
        "            { 1, VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 1, VK_SHADER_STAGE_FRAGMENT_BIT, NULL } };\n"
        "        VkDescriptorSetLayoutCreateInfo ci = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO };\n"
        "        ci.bindingCount = 2; ci.pBindings = b;\n"
        "        if (p_vkCreateDescriptorSetLayout(s_dev, &ci, NULL, &s_dsl_tex) != VK_SUCCESS) return vk_die(\"dsl tex\");\n"
        "        ci.bindingCount = 1; ci.pBindings = &b[0];\n"
        "        if (p_vkCreateDescriptorSetLayout(s_dev, &ci, NULL, &s_dsl_blit) != VK_SUCCESS) return vk_die(\"dsl blit\");\n",
        "Vulkan HD texture descriptor layout",
    )
    old_descriptor_block = '''    /* Descriptor pool + sets: ds_tex (1) + ds_pack (1) + blit ring (BLIT_DESC_RING). */
    {
        VkDescriptorPoolSize sizes[2] = {
            { VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, BLIT_DESC_RING + 2 },
            { VK_DESCRIPTOR_TYPE_STORAGE_IMAGE,          1 } };
        VkDescriptorPoolCreateInfo pci = { VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO };
        pci.maxSets = BLIT_DESC_RING + 2; pci.poolSizeCount = 2; pci.pPoolSizes = sizes;
        if (p_vkCreateDescriptorPool(s_dev, &pci, NULL, &s_dpool) != VK_SUCCESS) return vk_die("desc pool");
        VkDescriptorSetLayout layouts[2] = { s_dsl_tex, s_dsl_pack };
        VkDescriptorSet *sets[2] = { &s_ds_tex, &s_ds_pack };
        for (int i = 0; i < 2; i++) {
            VkDescriptorSetAllocateInfo ai = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO };
            ai.descriptorPool = s_dpool; ai.descriptorSetCount = 1; ai.pSetLayouts = &layouts[i];
            if (p_vkAllocateDescriptorSets(s_dev, &ai, sets[i]) != VK_SUCCESS) return vk_die("desc set alloc");
        }
        for (int i = 0; i < BLIT_DESC_RING; i++) {
            VkDescriptorSetAllocateInfo ai = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO };
            ai.descriptorPool = s_dpool; ai.descriptorSetCount = 1; ai.pSetLayouts = &s_dsl_blit;
            if (p_vkAllocateDescriptorSets(s_dev, &ai, &s_ds_blit_ring[i]) != VK_SUCCESS) return vk_die("blit set alloc");
        }
        /* ds_tex: raw mirror sampled. ds_pack: hr sampled + raw storage. */
        VkDescriptorImageInfo raw_smp = { s_samp, s_raw_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL };
        VkDescriptorImageInfo hr_smp  = { s_samp, s_vram_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL };
        VkDescriptorImageInfo raw_st  = { VK_NULL_HANDLE, s_raw_view, VK_IMAGE_LAYOUT_GENERAL };
        VkWriteDescriptorSet w[3] = {0};
        w[0].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[0].dstSet = s_ds_tex; w[0].dstBinding = 0;
        w[0].descriptorCount = 1; w[0].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; w[0].pImageInfo = &raw_smp;
        w[1].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[1].dstSet = s_ds_pack; w[1].dstBinding = 0;
        w[1].descriptorCount = 1; w[1].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; w[1].pImageInfo = &hr_smp;
        w[2].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[2].dstSet = s_ds_pack; w[2].dstBinding = 1;
        w[2].descriptorCount = 1; w[2].descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_IMAGE; w[2].pImageInfo = &raw_st;
        p_vkUpdateDescriptorSets(s_dev, 3, w, 0, NULL);
    }
'''
    new_descriptor_block = '''    /* One base draw set, one compute set, fixed HD descriptor slots, and blit ring. */
    {
        VkDescriptorPoolSize sizes[2] = {
            { VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER,
              BLIT_DESC_RING + 3 + 2 * VK_HD_CACHE_MAX },
            { VK_DESCRIPTOR_TYPE_STORAGE_IMAGE, 1 } };
        VkDescriptorPoolCreateInfo pci = { VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO };
        pci.maxSets = BLIT_DESC_RING + 2 + VK_HD_CACHE_MAX;
        pci.poolSizeCount = 2; pci.pPoolSizes = sizes;
        if (p_vkCreateDescriptorPool(s_dev, &pci, NULL, &s_dpool) != VK_SUCCESS) return vk_die("desc pool");
        VkDescriptorSetLayout layouts[2] = { s_dsl_tex, s_dsl_pack };
        VkDescriptorSet *sets[2] = { &s_ds_tex, &s_ds_pack };
        for (int i = 0; i < 2; i++) {
            VkDescriptorSetAllocateInfo ai = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO };
            ai.descriptorPool = s_dpool; ai.descriptorSetCount = 1; ai.pSetLayouts = &layouts[i];
            if (p_vkAllocateDescriptorSets(s_dev, &ai, sets[i]) != VK_SUCCESS) return vk_die("desc set alloc");
        }
        for (int i = 0; i < BLIT_DESC_RING; i++) {
            VkDescriptorSetAllocateInfo ai = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO };
            ai.descriptorPool = s_dpool; ai.descriptorSetCount = 1; ai.pSetLayouts = &s_dsl_blit;
            if (p_vkAllocateDescriptorSets(s_dev, &ai, &s_ds_blit_ring[i]) != VK_SUCCESS) return vk_die("blit set alloc");
        }
        for (int i = 0; i < VK_HD_CACHE_MAX; i++) {
            VkDescriptorSetAllocateInfo ai = { VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO };
            ai.descriptorPool = s_dpool; ai.descriptorSetCount = 1; ai.pSetLayouts = &s_dsl_tex;
            if (p_vkAllocateDescriptorSets(s_dev, &ai, &s_hd_desc[i]) != VK_SUCCESS) return vk_die("HD descriptor alloc");
        }
        VkDescriptorImageInfo raw_smp = { s_samp, s_raw_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL };
        VkDescriptorImageInfo fallback_smp = { s_hd_samp, s_hd_fallback_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL };
        VkDescriptorImageInfo hr_smp = { s_samp, s_vram_view, VK_IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL };
        VkDescriptorImageInfo raw_st = { VK_NULL_HANDLE, s_raw_view, VK_IMAGE_LAYOUT_GENERAL };
        VkWriteDescriptorSet w[4] = {0};
        w[0].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[0].dstSet = s_ds_tex; w[0].dstBinding = 0;
        w[0].descriptorCount = 1; w[0].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; w[0].pImageInfo = &raw_smp;
        w[1].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[1].dstSet = s_ds_tex; w[1].dstBinding = 1;
        w[1].descriptorCount = 1; w[1].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; w[1].pImageInfo = &fallback_smp;
        w[2].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[2].dstSet = s_ds_pack; w[2].dstBinding = 0;
        w[2].descriptorCount = 1; w[2].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; w[2].pImageInfo = &hr_smp;
        w[3].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; w[3].dstSet = s_ds_pack; w[3].dstBinding = 1;
        w[3].descriptorCount = 1; w[3].descriptorType = VK_DESCRIPTOR_TYPE_STORAGE_IMAGE; w[3].pImageInfo = &raw_st;
        p_vkUpdateDescriptorSets(s_dev, 4, w, 0, NULL);
        for (int i = 0; i < VK_HD_CACHE_MAX; i++) {
            VkWriteDescriptorSet hw[2] = {0};
            hw[0].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; hw[0].dstSet = s_hd_desc[i]; hw[0].dstBinding = 0;
            hw[0].descriptorCount = 1; hw[0].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; hw[0].pImageInfo = &raw_smp;
            hw[1].sType = VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET; hw[1].dstSet = s_hd_desc[i]; hw[1].dstBinding = 1;
            hw[1].descriptorCount = 1; hw[1].descriptorType = VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER; hw[1].pImageInfo = &fallback_smp;
            p_vkUpdateDescriptorSets(s_dev, 2, hw, 0, NULL);
        }
        s_tb_desc = s_ds_tex;
    }
'''
    text = replace_once(
        text, old_descriptor_block, new_descriptor_block,
        "Vulkan HD descriptor allocation",
    )
    text = replace_once(
        text,
        "    p_vkCmdBindDescriptorSets(cb, VK_PIPELINE_BIND_POINT_GRAPHICS, s_pl_tex, 0, 1, &s_ds_tex, 0, NULL);\n",
        "    p_vkCmdBindDescriptorSets(cb, VK_PIPELINE_BIND_POINT_GRAPHICS, s_pl_tex, 0, 1, &s_tb_desc, 0, NULL);\n",
        "Vulkan HD batch descriptor binding",
    )
    text = replace_once(
        text,
        "         s_texfilter != s_tb_filter ||\n"
        "         twx != s_tb_twin[0] || twy != s_tb_twin[1] || tox != s_tb_twin[2] || toy != s_tb_twin[3]))\n",
        "         s_texfilter != s_tb_filter || hd_set != s_tb_desc ||\n"
        "         twx != s_tb_twin[0] || twy != s_tb_twin[1] || tox != s_tb_twin[2] || toy != s_tb_twin[3]))\n",
        "Vulkan HD batch key",
    )
    text = replace_once(
        text,
        "    if (s_tcount == 0) {\n"
        "        s_tb_semi = semi; s_tb_mask = s_mask_set; s_tb_check = s_mask_check; s_tb_filter = s_texfilter;\n",
        "    if (s_tcount == 0) {\n"
        "        s_tb_desc = hd_set;\n"
        "        s_tb_semi = semi; s_tb_mask = s_mask_set; s_tb_check = s_mask_check; s_tb_filter = s_texfilter;\n",
        "Vulkan HD batch descriptor selection",
    )
    text = replace_once(
        text,
        "        vp[18] = s_pq_valid ? s_pq[i] : 0.0f;   /* a_q; 0 = affine */\n",
        RENDERER_APPEND_HD,
        "Vulkan HD vertex metadata",
    )
    text = replace_once(
        text,
        "static void free_staging(VkBuffer buf, VkDeviceMemory mem) {\n"
        "    staging_release(buf, mem);\n"
        "}\n\n"
        "/* hr -> raw mirror: pack the dirty rect via the compute pass (top-left sample of\n",
        "static void free_staging(VkBuffer buf, VkDeviceMemory mem) {\n"
        "    staging_release(buf, mem);\n"
        "}\n\n" + RENDERER_CACHE_HELPERS + "\n"
        "/* hr -> raw mirror: pack the dirty rect via the compute pass (top-left sample of\n",
        "Vulkan HD cache helper insertion",
    )
    # Resolve replacement after all pending CPU uploads have been made visible.
    text = replace_once(
        text,
        "    flush_pack_if_sampling(base_x, base_y, depth, clut_x, clut_y);\n\n"
        "    int twx = s_tw_mask_x, twy = s_tw_mask_y, tox = s_tw_off_x, toy = s_tw_off_y;\n",
        "    flush_pack_if_sampling(base_x, base_y, depth, clut_x, clut_y);\n\n"
        "    VkDescriptorSet hd_set = s_ds_tex;\n"
        "    float hd_source[4] = {0.0f, 0.0f, 0.0f, 0.0f};\n"
        "    float hd_mode = 0.0f;\n"
        "    if (gpu_hd_textures_replacements_enabled()) {\n"
        "        uint32_t window = (uint32_t)(s_tw_mask_x & 31) |\n"
        "                          ((uint32_t)(s_tw_mask_y & 31) << 5) |\n"
        "                          ((uint32_t)(s_tw_off_x & 31) << 10) |\n"
        "                          ((uint32_t)(s_tw_off_y & 31) << 15);\n"
        "        GpuHdTextureImage hd_image = {0};\n"
        "        if (gpu_hd_textures_acquire_draw(texpage, clut_x, clut_y, lim,\n"
        "                                         window, semi, &hd_image)) {\n"
        "            if (vk_hd_cache_get(&hd_image, &hd_set)) {\n"
        "                hd_source[0] = (float)hd_image.origin_u;\n"
        "                hd_source[1] = (float)hd_image.origin_v;\n"
        "                hd_source[2] = (float)hd_image.source_width;\n"
        "                hd_source[3] = (float)hd_image.source_height;\n"
        "                hd_mode = (float)hd_image.alpha_mode;\n"
        "                gpu_hd_textures_note_applied();\n"
        "            }\n"
        "            gpu_hd_textures_release_image(&hd_image);\n"
        "        }\n"
        "    }\n"
        "    int twx = s_tw_mask_x, twy = s_tw_mask_y, tox = s_tw_off_x, toy = s_tw_off_y;\n",
        "Vulkan HD resolver acquisition",
    )
    # Destroy cached VkImages after device idle and descriptor-set retirement.
    text = replace_once(
        text,
        "    if (s_dpool)    p_vkDestroyDescriptorPool(s_dev, s_dpool, NULL);\n",
        "    if (s_dpool)    p_vkDestroyDescriptorPool(s_dev, s_dpool, NULL);\n"
        "    vk_hd_cache_destroy_all();\n",
        "Vulkan HD cache shutdown",
    )
    text = replace_once(
        text,
        "    if (s_dsl_blit) p_vkDestroyDescriptorSetLayout(s_dev, s_dsl_blit, NULL);\n"
        "    if (s_samp)     p_vkDestroySampler(s_dev, s_samp, NULL);\n",
        "    if (s_dsl_blit) p_vkDestroyDescriptorSetLayout(s_dev, s_dsl_blit, NULL);\n"
        "    if (s_samp)     p_vkDestroySampler(s_dev, s_samp, NULL);\n"
        "    if (s_hd_samp)  p_vkDestroySampler(s_dev, s_hd_samp, NULL);\n"
        "    if (s_hd_fallback_view) p_vkDestroyImageView(s_dev, s_hd_fallback_view, NULL);\n"
        "    if (s_hd_fallback_img) p_vkDestroyImage(s_dev, s_hd_fallback_img, NULL);\n"
        "    if (s_hd_fallback_mem) p_vkFreeMemory(s_dev, s_hd_fallback_mem, NULL);\n",
        "Vulkan HD fallback cleanup",
    )
    if text != original:
        path.write_text(text, encoding="utf-8", newline="")
        return True
    return False


def patch_hd_manifest(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text = replace_once(
        text,
        'description = "Load compatible DuckStation PNG/JPEG/WebP packs with OpenGL or capture originals during gameplay. Exit the game to finish capture PNGs. No artwork is bundled."',
        'description = "Load compatible DuckStation PNG/JPEG/WebP packs with OpenGL or Vulkan, or capture originals during gameplay. Exit the game to finish capture PNGs. No artwork is bundled."',
        "HD texture mod manifest description",
    )
    text = replace_once(
        text,
        'description = "Disabled by default. Install PNG/JPEG/WebP artwork in replacements, or enable Dump textures to collect originals. Exit the game to finish capture PNGs in dumps. Options apply on Play. OpenGL displays replacements; other backends retain original artwork."',
        'description = "Disabled by default. Install PNG/JPEG/WebP artwork in replacements, or enable Dump textures to collect originals. Exit the game to finish capture PNGs in dumps. Options apply on Play. OpenGL and Vulkan display replacements; software retains original artwork."',
        "HD texture feature description",
    )
    text = replace_once(
        text,
        'description = "Display matching PNG/JPEG/WebP artwork from replacements in OpenGL. Unsupported or missing replacements retain the original artwork."',
        'description = "Display matching PNG/JPEG/WebP artwork from replacements in OpenGL or Vulkan. Unsupported or missing replacements retain the original artwork."',
        "HD texture replacement option description",
    )
    if text != original:
        path.write_text(text, encoding="utf-8", newline="")
        return True
    return False


def patch_hd_docs(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    original = text
    text = replace_once(
        text,
        "Use **OpenGL** to display replacements. Software and Vulkan can collect dumps\n"
        "but continue to display the original artwork.",
        "Use **OpenGL** or **Vulkan** to display replacements. Software can collect dumps\n"
        "but continues to display the original artwork.",
        "HD texture backend support paragraph",
    )
    text = replace_once(
        text,
        "and select OpenGL to see the example title textures.",
        "and select OpenGL or Vulkan to see the example title textures.",
        "HD texture example backend instruction",
    )
    text = replace_once(
        text,
        "5. Select **OpenGL** in Settings, then click **Play**.",
        "5. Select **OpenGL** or **Vulkan** in Settings, then click **Play**.",
        "HD texture install backend instruction",
    )
    text = replace_once(
        text,
        "using OpenGL to check the artwork.",
        "using OpenGL or Vulkan to check the artwork.",
        "HD texture replacement check instruction",
    )
    text = replace_once(
        text,
        "## Dump and edit textures\n",
        "Vulkan replacement draws use the same texture and palette lookup as OpenGL\n"
        "and preserve native PS1 STP blending. The current Vulkan upload cache uses\n"
        "a single mip level, so strong minification can look different from OpenGL.\n\n"
        "## Dump and edit textures\n",
        "HD texture Vulkan sampling note",
    )
    if text != original:
        path.write_text(text, encoding="utf-8", newline="")
        return True
    return False

def apply(framework: Path) -> str:
    framework = framework.resolve()
    if not (framework / ".git").exists():
        raise RuntimeError(f"Not a Git checkout: {framework}")
    revision = run_git(framework, "rev-parse", "HEAD").stdout.strip()
    if revision != EXPECTED_FRAMEWORK_REVISION:
        raise RuntimeError(
            f"Wrong PSXRecomp revision: expected {EXPECTED_FRAMEWORK_REVISION}, got {revision}"
        )

    paths = [framework / item for item in TARGETS]
    if any(not p.is_file() for p in paths):
        raise RuntimeError("Pinned runtime is missing one or more Vulkan HD texture sources.")
    snapshots = {p: p.read_text(encoding="utf-8") for p in paths}

    # A previous configure may already have patched the renderer but not yet
    # updated the UI package metadata. Keep metadata migration idempotent.
    renderer_already_patched = CACHE_MARKER in snapshots[paths[0]]
    changed = []
    try:
        if renderer_already_patched:
            if patch_hd_manifest(paths[3]): changed.append(TARGETS[3])
            if patch_hd_docs(paths[4]): changed.append(TARGETS[4])
            run_git(framework, "diff", "--check")
            return "already applied" if not changed else "updated HD texture UI metadata"
        
        renderer = snapshots[paths[0]]
        vert = snapshots[paths[1]]
        frag = snapshots[paths[2]]

        # Validate source anchors before the first write. This makes failure
        # atomic rather than leaving a half-patched submodule.
        def require(source: str, anchor: str, label: str) -> None:
            if source.count(anchor) != 1:
                raise RuntimeError(f"{label}: expected one source anchor, found {source.count(anchor)}")

        require(renderer, RENDERER_INCLUDE, "Vulkan HD include")
        require(renderer, "static VkDescriptorSet s_ds_tex;\nstatic VkDescriptorSet s_ds_pack;\n", "descriptor globals")
        require(renderer, "#define TEXV 19\n", "textured vertex stride")
        require(renderer, "VkVertexInputAttributeDescription attrs[9]; uint32_t nattr;", "vertex attribute array")
        require(renderer, "    if (p_vkCreateSampler(s_dev, &sci, NULL, &s_samp) != VK_SUCCESS) return vk_die(\"sampler failed\");\n", "fallback image insertion")
        require(renderer, "        VkDescriptorSetLayoutBinding b = { 0, VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER, 1,\n", "texture descriptor layout")
        require(renderer, "        attrs[8] = (VkVertexInputAttributeDescription){ 8, 0, VK_FORMAT_R32_SFLOAT, 72 };  /* a_q */\n", "vertex attribute insertion")
        require(renderer, "    p_vkCmdBindDescriptorSets(cb, VK_PIPELINE_BIND_POINT_GRAPHICS, s_pl_tex, 0, 1, &s_ds_tex, 0, NULL);\n", "batch descriptor binding")
        require(renderer, "         s_texfilter != s_tb_filter ||\n", "batch texture key")
        require(renderer, "    if (s_tcount == 0) {\n        s_tb_semi = semi;", "batch descriptor selection")
        require(renderer, "static void free_staging(VkBuffer buf, VkDeviceMemory mem) {\n    staging_release(buf, mem);\n}\n\n/* hr -> raw mirror: pack the dirty rect via the compute pass (top-left sample of\n", "HD cache helper insertion")
        require(renderer, "        vp[18] = s_pq_valid ? s_pq[i] : 0.0f;   /* a_q; 0 = affine */\n", "vertex hd metadata")
        require(renderer, "    flush_pack_if_sampling(base_x, base_y, depth, clut_x, clut_y);\n\n    int twx =", "resolver insertion")
        require(renderer, "    cpres_cache_free();       /* FMV CPU-present cached image + staging */\n", "shutdown cache")
        require(renderer, "    if (s_dsl_blit) p_vkDestroyDescriptorSetLayout(s_dev, s_dsl_blit, NULL);\n", "fallback image cleanup")
        require(vert, "layout(location = 8) in float a_q;\n", "vertex shader attributes")
        require(vert, "layout(location = 8) flat   out int  v_persp;\n", "vertex shader outputs")
        require(vert, "    v_limits = ivec4(floor(a_limits + 0.5));\n", "vertex shader assignments")
        require(frag, "layout(location = 8) flat   in int  v_persp;  /* 1 = use v_uv_p, else affine */\n", "fragment shader varyings")
        require(frag, "layout(set = 0, binding = 0) uniform usampler2D u_vram;\n", "fragment shader descriptors")
        require(frag, "vec3 col5(int raw) {\n    return vec3(float(raw & 31), float((raw >> 5) & 31), float((raw >> 10) & 31)) / 31.0;\n}\n", "fragment shader helper")
        require(frag, "    if (pc.u_filter == 0) {\n", "fragment shader branch")
        require(snapshots[paths[3]], 'description = "Load compatible DuckStation PNG/JPEG/WebP packs with OpenGL or capture originals during gameplay.', "HD texture manifest")
        require(snapshots[paths[4]], "Use **OpenGL** to display replacements. Software and Vulkan can collect dumps", "HD texture documentation")

        if patch_renderer(paths[0]): changed.append(TARGETS[0])
        if patch_vertex_shader(paths[1]): changed.append(TARGETS[1])
        if patch_fragment_shader(paths[2]): changed.append(TARGETS[2])
        if patch_hd_manifest(paths[3]): changed.append(TARGETS[3])
        if patch_hd_docs(paths[4]): changed.append(TARGETS[4])

        patched_renderer = paths[0].read_text(encoding="utf-8")
        paths[0].write_text(patched_renderer + "\n/* " + CACHE_MARKER + " */\n", encoding="utf-8", newline="")
        run_git(framework, "diff", "--check")
    except Exception:
        for path, contents in snapshots.items():
            path.write_text(contents, encoding="utf-8", newline="")
        raise

    return "applied" if changed else "already applied"

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", type=Path, required=True,
                        help="Path to the pinned PSXRecomp checkout")
    args = parser.parse_args()
    print(f"{PATCH_NAME}: {apply(args.framework)}")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
