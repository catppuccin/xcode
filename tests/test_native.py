"""Native color fidelity, legacy coverage, and generation regression checks."""
# Adapted from kylereddoch/catppuccin-xcode; MIT notice: native/LICENSE.
import importlib.util
import json
import math
from pathlib import Path
import plistlib
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("generate_native", ROOT / "scripts/generate_native.py")
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def decode_hex(color):
    lightness = color["lightness"]["exact"]
    chroma = color["chroma"]["exact"]
    hue = color["hue"]["radians"]
    a, b = chroma * math.cos(hue), chroma * math.sin(hue)
    l = (lightness + .3963377774 * a + .2158037573 * b) ** 3
    m = (lightness - .1055613458 * a - .0638541728 * b) ** 3
    s = (lightness - .0894841775 * a - 1.291485548 * b) ** 3
    linear = [
        4.0767416621 * l - 3.3077115913 * m + .2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s,
        -.0041960863 * l - .7034186147 * m + 1.707614701 * s,
    ]
    rgb = [12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055 for v in linear]
    return "#" + "".join(f"{round(v * 255):02x}" for v in rgb)


def flatten(data):
    return {f"{key}/{sub}" if sub else key: value
            for key, item in data.items()
            for sub, value in (item.items() if isinstance(item, dict) else [(None, item)])}


class NativeThemeTests(unittest.TestCase):
    def test_generation_and_appearance(self):
        for flavor in generate.FLAVORS:
            with self.subTest(flavor=flavor):
                actual = json.loads(generate.theme_path(flavor).read_text())
                self.assertEqual(actual, generate.build_theme(flavor))
                self.assertEqual(actual["fileVersion"], 1)
                self.assertEqual(actual["recipe"]["colorScheme"], "light" if flavor == "latte" else "dark")
                self.assertEqual(len(actual["recipe"]["palette"]["colorOverrides"]), 38)

    def test_complete_legacy_coverage_and_matching_colors(self):
        coverage = json.loads((ROOT / "native/coverage.json").read_text())
        extras = json.loads((ROOT / "native/supplemental-colors.json").read_text())
        statuses = {"direct", "approximation", "merged", "unexposed", "separate-setting", "metadata"}
        for flavor, extra in extras.items():
            source = flatten(plistlib.loads((ROOT / "themes" / f"Catppuccin {extra['name']}.xccolortheme").read_bytes()))
            self.assertEqual(set(source), set(coverage))
            recipe = json.loads(generate.theme_path(flavor).read_text())["recipe"]
            for setting, disposition in coverage.items():
                with self.subTest(flavor=flavor, setting=setting):
                    self.assertIn(disposition["status"], statuses)
                    if disposition["status"] != "direct":
                        self.assertTrue(disposition.get("note"))
                    if disposition["status"] not in {"direct", "approximation"}:
                        continue
                    target = disposition["target"]
                    native = recipe["background"]["customColor"] if target == "background" else next(iter(recipe["palette"]["colorOverrides"][target].values()))
                    self.assertEqual(decode_hex(native), generate.legacy_hex(source[setting]))

    def test_native_seeds_and_supplemental_colors(self):
        extras = json.loads((ROOT / "native/supplemental-colors.json").read_text())
        for flavor, extra in extras.items():
            recipe = json.loads(generate.theme_path(flavor).read_text())["recipe"]
            self.assertEqual(decode_hex(recipe["palette"]["primary"]["custom"]), extra["lavender"])
            self.assertEqual(decode_hex(recipe["palette"]["colorOverrides"]["diffDeletion"]["color"]), extra["red"])
            self.assertEqual(recipe["palette"]["secondary"]["custom"], recipe["background"]["customColor"])
            roles = recipe["palette"]["colorOverrides"]
            for parent, child in {"projectType": "projectType.type", "otherType": "otherType.type", "projectMember": "projectMember.function", "otherMember": "otherMember.function", "commentEmphasized": "comment", "diffAddition": "string"}.items():
                self.assertEqual(roles[parent], roles[child])
            for role, entry in roles.items():
                key = "colorWithOpacity" if role in {"selectedTextBackgroundColor", "currentLineHighlight"} else "color"
                self.assertEqual(set(entry), {key})
                self.assertEqual(entry[key]["gamut"], "sRGB")
                self.assertEqual(entry[key]["opacity"], 1)

    def test_legacy_rgba_rejects_unsupported_values(self):
        for value in ["0 0 0", "0 0 0 .5", "2 0 0 1", "nan 0 0 1"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                generate.legacy_hex(value)


if __name__ == "__main__":
    unittest.main()
