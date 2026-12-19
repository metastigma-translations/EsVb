import hashlib
import importlib.util
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "prepare_epica_overlay_captures.py"
SPEC = importlib.util.spec_from_file_location("prepare_epica_overlay_captures", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class PrepareEpicaCapturesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.overlay_dir = self.root / "overlays"
        self.overlay_dir.mkdir()
        self.identity = {
            "sha256": MODULE.EXPECTED_EXE_SHA256,
            "entry_pc": MODULE.EXPECTED_EXE_ENTRY,
            "load_address": MODULE.EXPECTED_EXE_LOAD,
            "text_size": MODULE.EXPECTED_EXE_TEXT_SIZE,
        }
        self.specs = {}
        self.overlays = []
        for resource_id in range(4):
            image = bytearray(range(32))
            struct.pack_into("<I", image, 8, MODULE.JR_RA)
            if resource_id == 1:
                struct.pack_into("<I", image, 16, MODULE.JR_RA)
            digest = hashlib.sha256(image).hexdigest()
            self.specs[resource_id] = (
                len(image), digest, 1 + (resource_id == 1)
            )
            (self.overlay_dir /
             f"epica_resource_{resource_id:03d}.bin").write_bytes(image)
            roots = [{
                "resource_id": resource_id,
                "status": "confirmed",
                "entry_pc": MODULE.OVERLAY_BASE + 16,
                "image_offset": 16,
                "entry_call_pcs": [0x80012000 + resource_id * 4],
                "load_call_pcs": [0x80011000 + resource_id * 4],
            }]
            if resource_id == 1:
                roots.append({
                    "resource_id": 1,
                    "status": "candidate",
                    "entry_pc": MODULE.OVERLAY_BASE + 24,
                    "image_offset": 24,
                    "entry_call_pcs": [0x80013000],
                    "load_call_pcs": [],
                    "note": "candidate load provenance",
                })
            self.overlays.append({
                "resource_id": resource_id,
                "load_address": MODULE.OVERLAY_BASE,
                "size": len(image),
                "sha256": digest,
                "entry_roots": roots,
            })
        self.manifest = {
            "schema": MODULE.MANIFEST_SCHEMA,
            "source_exe_identity": self.identity,
            "overlays": self.overlays,
        }
        self.patches = mock.patch.object(MODULE, "OVERLAY_SPECS", self.specs)
        self.patches.start()

    def tearDown(self):
        self.patches.stop()
        self.temp.cleanup()

    def test_builds_four_image_specific_static_captures(self):
        captures = MODULE.build_captures(
            self.manifest, self.overlay_dir, self.identity
        )
        self.assertEqual(len(captures), 4)
        self.assertEqual(
            [len(c["static_discovery_entry_pcs"]) for c in captures],
            [1, 2, 1, 1],
        )
        for resource_id, capture in enumerate(captures):
            self.assertEqual(capture["schema"], MODULE.PSXRECOMP_SCHEMA)
            self.assertEqual(capture["load_addr"], "0x8006BDB8")
            self.assertEqual(capture["esvb_resource_id"], resource_id)
            self.assertNotIn("executed_pcs", capture)
            self.assertNotIn("function_entry_pcs", capture)

    def test_accepts_analyzer_stored_payload_size_field(self):
        for item in self.manifest["overlays"]:
            item["stored_payload_size"] = item.pop("size")
        captures = MODULE.build_captures(
            self.manifest, self.overlay_dir, self.identity
        )
        self.assertEqual(len(captures), 4)
        self.assertEqual(
            [len(c["static_discovery_entry_pcs"]) for c in captures],
            [1, 2, 1, 1],
        )

    def test_rejects_conflicting_manifest_size_fields(self):
        item = self.manifest["overlays"][0]
        item["stored_payload_size"] = item["size"] + 4
        with self.assertRaisesRegex(ValueError, "manifest size fields disagree"):
            MODULE.build_captures(self.manifest, self.overlay_dir, self.identity)

    def test_candidate_can_be_omitted(self):
        captures = MODULE.build_captures(
            self.manifest, self.overlay_dir, self.identity,
            include_candidates=False,
        )
        self.assertEqual(
            [len(c["static_discovery_entry_pcs"]) for c in captures],
            [1, 1, 1, 1],
        )

    def test_rejects_modified_overlay_bytes(self):
        target = self.overlay_dir / "epica_resource_002.bin"
        raw = bytearray(target.read_bytes())
        raw[0] ^= 0x01
        target.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            MODULE.build_captures(self.manifest, self.overlay_dir, self.identity)

    def test_rejects_modified_root_boundary(self):
        bad = json.loads(json.dumps(self.manifest))
        bad["overlays"][0]["entry_roots"][0]["image_offset"] = 20
        with self.assertRaisesRegex(ValueError, "root PC/offset mismatch"):
            MODULE.build_captures(bad, self.overlay_dir, self.identity)

    def test_rejects_wrong_executable_identity(self):
        wrong = dict(self.identity, sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "does not match the supplied EXE"):
            MODULE.build_captures(self.manifest, self.overlay_dir, wrong)


if __name__ == "__main__":
    unittest.main()
