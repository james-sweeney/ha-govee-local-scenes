import base64
import importlib
from pathlib import Path
import sys
import types
import unittest

PACKAGE = Path(__file__).resolve().parents[1] / "custom_components" / "govee_light_local"
if "govee_light_local" not in sys.modules:
    package = types.ModuleType("govee_light_local")
    package.__path__ = [str(PACKAGE)]
    sys.modules["govee_light_local"] = package

led_patterns = importlib.import_module("govee_light_local.led_patterns")
scene_library = importlib.import_module("govee_light_local.scene_library")


class LedPatternsTest(unittest.TestCase):
    def test_rgb_200_matches_verified_hardware_frames(self):
        scene = led_patterns.led_scene(["#ff0000", "#00ff00", "#0000ff"], span=200)
        self.assertEqual(scene["code"], 12402)
        self.assertEqual(scene["type"], 2)
        self.assertEqual(scene["param"], "ASDIAAABAgH//wAAFBQBABQD/wAAAP8AAAD/EAD8AACAAA==")
        frames = [
            f.hex()
            for f in scene_library.scene_packets(scene["code"], scene["param"], scene["type"])
        ]
        self.assertEqual(
            frames,
            [
                "a3000103020120c80000010201ffff0000141448",
                "a30101001403ff000000ff000000ff1000fc00a7",
                "a3ff0080000000000000000000000000000000dc",
                "3305047230000000000000000000000000000070",
            ],
        )

    def test_default_span_is_zero_for_full_string(self):
        raw = base64.b64decode(led_patterns.led_param(["#ff0000", None]))
        # Outer: 1 layer, record length 23 + 3*2 = 29
        self.assertEqual(raw[0], 1)
        self.assertEqual(raw[1], 29)
        record = raw[2:]
        self.assertEqual(record[0], 0)  # span = 0 (all LEDs)
        self.assertEqual(record[12], 1)  # pattern = 1
        self.assertEqual(record[13], 0)  # speed = 0
        self.assertEqual(record[15], 2)  # color count
        self.assertEqual(record[16:22], bytes([0xFF, 0x00, 0x00, 0x00, 0x00, 0x00]))

    def test_max_colors_fits_single_byte_record_length(self):
        colors = [f"#{i:02x}80ff" for i in range(led_patterns.MAX_LED_COLORS)]
        record = led_patterns.build_led_layer(colors)
        self.assertEqual(len(record), 254)

    def test_invalid_inputs_are_refused(self):
        with self.assertRaises(ValueError):
            led_patterns.led_param([])
        with self.assertRaises(ValueError):
            led_patterns.led_param(["#ff0000"] * (led_patterns.MAX_LED_COLORS + 1))
        with self.assertRaises(ValueError):
            led_patterns.led_param(["#ff0000"], span=256)
        with self.assertRaises(ValueError):
            led_patterns.led_param(["#ff0000"], speed=-1)
        with self.assertRaises(ValueError):
            led_patterns.led_param(["not-a-color"])


if __name__ == "__main__":
    unittest.main()
