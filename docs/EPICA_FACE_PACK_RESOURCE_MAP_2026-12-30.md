# Original EPICA portrait-pack mapping — 2026-12-30

## Confirmed source identity

The complete original `EPICA.BIN` resource range **215–264** is byte-for-byte identical to `VBRBC/Game/Content/Portraits/Face00.pack` through `Face49.pack` respectively. This is a direct source mapping, not a visual or filename inference:

- Original `EPICA.BIN` SHA-256: `cc3ad5580d3705cf428abd9058a35ffab08f8f61a61d2399e48874c789b5236e`.
- Resource mapping: `face_index = resource_id - 215` (one-to-one across all 50 entries).
- All 50 resource sizes and Git blob SHA-1 values match the corresponding VBRBC repository blobs.
- Each pack has an 8×`uint16` little-endian offset table, a 64-byte / 32-word palette region at `[0x10,0x50)`, and six non-empty compressed frame blocks.
- All 300 frame blocks begin with marker `0x00078005`; the format validator checks the block boundaries and marker but does not decompress or label the expression semantics.
- The complete file corpus contains 48 distinct byte sequences; `Face23.pack`, `Face25.pack`, and `Face32.pack` are an exact duplicate group.

The first pack was independently compared to the user's library file `Face00.pack` and matched all 6,092 bytes. The entire 50-entry corpus was independently compared using canonical Git blob SHA-1 (`SHA1("blob " + size + NUL + payload)`) against the VBRBC Git tree; all 50 IDs matched.

## Resource 215–264 map

| EPICA ID | Face pack | EPICA offset | Bytes | Git blob SHA-1 |
|---:|---|---:|---:|---|
| 215 | Face00.pack | `0x529000` | 6,092 | `e7e15c0996c17f12a13aee1a97598e5640631011` |
| 216 | Face01.pack | `0x52A800` | 6,228 | `6fa98e47b0ae5ed4da5d7bbe6bdd9cabcf1021f2` |
| 217 | Face02.pack | `0x52C800` | 5,488 | `fb40060533fddf64aeaba07eccc5dab60c4fae06` |
| 218 | Face03.pack | `0x52E000` | 6,428 | `d6fc1a7dade21cf186bcb765da74334515a64103` |
| 219 | Face04.pack | `0x530000` | 5,928 | `2f87ceaba34f9e1b38c11ce58058609c99e3035e` |
| 220 | Face05.pack | `0x531800` | 5,784 | `e2f25d99850d68e2bdf3523fb6a5f1d3a95e4305` |
| 221 | Face06.pack | `0x533000` | 5,400 | `773b6c76e8d91f5c86093170b2272902ebbdde11` |
| 222 | Face07.pack | `0x534800` | 6,000 | `d577b00936083d6d1516497493af90d7b6996dbf` |
| 223 | Face08.pack | `0x536000` | 6,404 | `9d38f9eb3598c5d1c5b7d4ece1c5a85064ba21e3` |
| 224 | Face09.pack | `0x538000` | 6,516 | `c0ce4de596ebe321133edf8b439da40181889d8a` |
| 225 | Face10.pack | `0x53A000` | 5,816 | `4c6e41046751c3c093aecf9b66d57eedffc1b23b` |
| 226 | Face11.pack | `0x53B800` | 5,512 | `aaa4b0375bf94c5074d5d7f23bdf0a9f83f78ff9` |
| 227 | Face12.pack | `0x53D000` | 6,212 | `4b6420da7b4f4b98c059079fa98e5fcbb564ddf3` |
| 228 | Face13.pack | `0x53F000` | 5,600 | `627d5b77e0b096ca471a147d0a5965718b6d27a2` |
| 229 | Face14.pack | `0x540800` | 5,416 | `2a02fb841e8df5ac1434672aeb08e8f517420d16` |
| 230 | Face15.pack | `0x542000` | 5,864 | `1e924c6943cdcb5bc7bc905b76bfc7aa87de1a88` |
| 231 | Face16.pack | `0x543800` | 5,988 | `16403454b008a9504ccd57b8e3d3759e9fb7a262` |
| 232 | Face17.pack | `0x545000` | 5,996 | `92084eceb8bffc065b66301e53a8b01f606dafe3` |
| 233 | Face18.pack | `0x546800` | 6,360 | `6d8ed18a4f618d615f9defae972957b40e2d4984` |
| 234 | Face19.pack | `0x548800` | 5,348 | `27001aebd1c24487ecf038c106943d2cd7596258` |
| 235 | Face20.pack | `0x54A000` | 5,416 | `b96c4ef13e7629476510f6d6f79e9478129a2ff5` |
| 236 | Face21.pack | `0x54B800` | 5,772 | `02046413cc65556e3a3e143a0b4aa6ff450df863` |
| 237 | Face22.pack | `0x54D000` | 5,632 | `ee6661192c1a96c0c5d039a9d0ea2fbf50cfc5f7` |
| 238 | Face23.pack | `0x54E800` | 2,592 | `6b0b137bb34025546073e46ff63c9901c028268e` |
| 239 | Face24.pack | `0x54F800` | 6,124 | `3595896faa51f1dcd37fd843e1886f7ae264af3f` |
| 240 | Face25.pack | `0x551000` | 2,592 | `6b0b137bb34025546073e46ff63c9901c028268e` |
| 241 | Face26.pack | `0x552000` | 5,520 | `e2b22e8b0abdbbe9df8421f9409dea9e289ee4e7` |
| 242 | Face27.pack | `0x553800` | 6,396 | `a67234686884d3635c6e2e63705d41936bd54f02` |
| 243 | Face28.pack | `0x555800` | 5,732 | `86428befe4b27702a34f5336550f8e0d1160f860` |
| 244 | Face29.pack | `0x557000` | 5,696 | `d6cdd5334259c6d5f29198d90a8f0026d1b8cee5` |
| 245 | Face30.pack | `0x558800` | 5,488 | `e35b971ce68e266972a0c3d48199dfe12a7a99d4` |
| 246 | Face31.pack | `0x55A000` | 6,252 | `f09781a61d40e229eec185e8132ab7331e0c5b13` |
| 247 | Face32.pack | `0x55C000` | 2,592 | `6b0b137bb34025546073e46ff63c9901c028268e` |
| 248 | Face33.pack | `0x55D000` | 6,324 | `a79fc1262886c589e3f9c52a0c64eaa0409e0382` |
| 249 | Face34.pack | `0x55F000` | 3,336 | `5aff09ccd2d69f3ba03822d6601fa0f9fd62f508` |
| 250 | Face35.pack | `0x560000` | 6,076 | `41f05eac2dab7554c6abdc11927401ee42cb28de` |
| 251 | Face36.pack | `0x561800` | 6,484 | `6ce5df8ecec0dae373a54ab489f325380ab4db1f` |
| 252 | Face37.pack | `0x563800` | 5,960 | `6ade3702eeea22809dc1ee3f0e21fee2d5383cd0` |
| 253 | Face38.pack | `0x565000` | 6,344 | `b77b5235a5a9f2c47916b89ce6948843c0a77660` |
| 254 | Face39.pack | `0x567000` | 5,552 | `6d87778b0ee568609c892aae06704cf8a90f2e92` |
| 255 | Face40.pack | `0x568800` | 6,512 | `df5c78b0b1bdebd3f13e09d245e71af1ba7c1f7a` |
| 256 | Face41.pack | `0x56A800` | 5,688 | `5b0e473b796a727936cc09a77acc2ba885f4079d` |
| 257 | Face42.pack | `0x56C000` | 5,272 | `5e8138831a93073b6ab86c406685e7e06c4e7e74` |
| 258 | Face43.pack | `0x56D800` | 4,700 | `aafeba79104202c9a18de7905ad67a0f7ca175b8` |
| 259 | Face44.pack | `0x56F000` | 4,924 | `8aca3fe61d8ce140312e5bbc022a88e49cfbdff9` |
| 260 | Face45.pack | `0x570800` | 5,404 | `f1e9a726d732dfa7605bd4e33623c9b829ce29f0` |
| 261 | Face46.pack | `0x572000` | 5,320 | `7534782d1c01016b96d0782cb85ca3aa9e944d4e` |
| 262 | Face47.pack | `0x573800` | 5,056 | `73ce3d122708a88b6e340e5ca8ccb5603b91b6c6` |
| 263 | Face48.pack | `0x575000` | 5,936 | `f790e03c331c7979c36094b4678e1d3c511a7b7b` |
| 264 | Face49.pack | `0x576800` | 4,808 | `137a097cb390c71a26e0cfcb03f3b62d04f988a1` |

## Original PS1 load-path evidence

A corrected MIPS ELF layout for EPICA `Resource 3` (the eight-byte resource header is retained and `.text` is placed at the actual overlay base `0x8006BDB8`) gives a concrete startup load path:

- Resource 3 function `0x8007684C` is called from `0x8007FD30`.
- The function calls the original EXE raw-resource loader `0x8001479C` with resource IDs `0xD7` (decimal 215 / `Face00.pack`) and `0xD8` (decimal 216 / `Face01.pack`).
- The respective destination pointers are formed from the active object pointer plus `0x43948` and `0x49548`.
- This confirms that the original game's Resource 3 initialization path loads `Face00.pack` and `Face01.pack` from the exact EPICA entries mapped above.

Scope boundary: this is a load-path proof, **not yet a complete portrait render proof**. It does not show how the loaded blocks are decoded, which later routines consume the two buffers, or how the other 48 pack IDs are selected. Do not equate this startup preload with the complete character/animation selector.

A separate Resource 3 path indexes `0x80085B44` from a bounded `+0x22CE` state and loads TIM resource IDs `265, 267, ..., 337` plus the adjacent ID. This is a different EPICA resource family (IDs 265+) and must not be conflated with `FaceNN.pack` IDs 215–264. The TIM catalog identifies those entries as texture/page resources; this path is not accepted as the portrait-pack selector.

The script parser path at `0x8007B0EC` passes two script bytes to `0x80076A54`. The semantic meaning of those bytes has not been demonstrated; they are not labelled as blink/lip or portrait state here.

## Reproducible audit

`tools/port/audit_face_pack_resources.py` validates the EPICA directory entries, pack headers, six frame-block boundaries and marker, then emits each payload's SHA-256 and canonical Git blob SHA-1. It also supports optional byte-for-byte comparison against a directory of `FaceNN.pack` references and extraction of verified payload copies.

The tool's synthetic self-test passes. Against the original user-library EPICA it reports 50 packs / 300 frame blocks and the expected source SHA-256. A direct reference comparison was run for the available library `Face00.pack`; all 50 Git blob SHA-1 values were separately checked against VBRBC's tracked Face packs.

## Next implementation gate

1. Follow the stored `base+0x43948` / `base+0x49548` pointers to their consumers and find the generic path that selects IDs 217–264.
2. Locate the Face block decompressor and the six-slot selection/update routine in the original runtime.
3. Connect one known selector change to the original draw packet/VRAM update, then use that exact guest state as the PSXRecomp hook boundary for an animated HD replacement.

Do not ship a static texture substitution as completion. The required result remains a synchronized sequence of visible portrait states, with an Original/HD choice and a real runtime comparison.