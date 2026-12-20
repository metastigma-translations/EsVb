import importlib.util
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

codec = load_module("epica_tool_for_inner_test", ROOT / "epica_tool.py")
helper = load_module("unpack_resource_lzss_test", ROOT / "unpack_resource_lzss.py")

def make_resource():
    header_size = 0x14
    boundaries = [0x40, 0x60, 0x80, 0xA0]
    header = struct.pack("<I4I", header_size, *boundaries)
    data = bytearray(b"\x00" * boundaries[-1])
    data[:header_size] = header
    value = "今日は".encode("cp932")
    data[0x20:0x20 + len(value)] = value
    value = "日本語です".encode("cp932")
    data[0x48:0x48 + len(value)] = value
    value = "王国と".encode("cp932")
    data[0x68:0x68 + len(value)] = value
    return bytes(data)

class InnerResourceLzssTests(unittest.TestCase):
    def test_dynamic_header_resource_decodes_without_signature_magic(self):
        source = make_resource()
        packed = codec.lzss_encode(source)
        self.assertNotEqual(packed[2:4], b"\xBB\xC0")
        decoded, info, consumed_header = helper.probe_header_and_decode(packed, codec)
        self.assertEqual(decoded, source)
        self.assertEqual(info["header_size"], 0x14)
        self.assertEqual(info["segment_boundaries"][-1], len(source))
        self.assertEqual(info["compressed_bytes_consumed"], len(packed))
        self.assertGreater(consumed_header, 0)

    def test_dynamic_header_resource_can_be_recompressed_after_edit(self):
        edited = bytearray(make_resource())
        edited[0x22] ^= 0x01
        packed = codec.encode_dynamic_lzss_resource(bytes(edited))
        decoded, consumed = codec.lzss_decode(packed, len(edited))
        self.assertEqual(decoded, bytes(edited))
        self.assertEqual(consumed, len(packed))

    def test_dynamic_header_resource_can_be_recompressed_after_segment_resize(self):
        edited = bytearray(make_resource())
        edited.extend(b"NEW TEXT")
        struct.pack_into("<I", edited, 0x10, len(edited))
        packed = codec.encode_dynamic_lzss_resource(bytes(edited))
        decoded, consumed = codec.lzss_decode(packed, len(edited))
        self.assertEqual(decoded, bytes(edited))
        self.assertEqual(consumed, len(packed))

    def test_dynamic_header_rejects_stale_final_boundary(self):
        edited = make_resource() + b"extra"
        with self.assertRaisesRegex(ValueError, "final boundary"):
            codec.encode_dynamic_lzss_resource(edited)

    def test_invalid_resource_is_rejected(self):
        with self.assertRaises(ValueError):
            helper.probe_header_and_decode(b"not an inner LZSS stream", codec)

if __name__ == "__main__":
    unittest.main(verbosity=2)
