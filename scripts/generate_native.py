#!/usr/bin/env python3
"""Generate Xcode 27 workspace themes from the existing Whiskers-generated themes.

Shared colors come from the legacy files. Supplemental colors are pinned in
native/supplemental-colors.json; see docs/xcode-27.md for provenance.
"""
# Adapted from kylereddoch/catppuccin-xcode; MIT notice: native/LICENSE.
import argparse
import json
import math
from pathlib import Path
import plistlib

ROOT = Path(__file__).resolve().parents[1]
FLAVORS = ("latte", "frappe", "macchiato", "mocha")


def legacy_hex(value):
    channels = [float(channel) for channel in value.split()]
    if len(channels) != 4 or channels[3] != 1:
        raise ValueError(f"Expected opaque legacy RGBA, got {value!r}")
    if any(not 0 <= channel <= 1 for channel in channels):
        raise ValueError(f"Legacy RGBA out of range: {value!r}")
    # The legacy generator rounds to six decimals; recover exact 8-bit sRGB.
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in channels[:3])


def to_oklch(hex_color):
    """Convert an sRGB hex color to Xcode's exact OKLCH representation."""
    value = hex_color.removeprefix("#")
    rgb = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    r, g, b = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb]
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    lightness = .2104542553 * l + .793617785 * m - .0040720468 * s
    a = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s
    b = .0259040371 * l + .7827717662 * m - .808675766 * s
    return {
        # Normalize libm's trailing-bit differences across macOS and Linux.
        # Twelve decimals preserve every 8-bit sRGB palette value exactly.
        "chroma": {"exact": round(math.hypot(a, b), 12)},
        "gamut": "sRGB",
        "hue": {"radians": round(math.atan2(b, a) % (2 * math.pi), 12)},
        "lightness": {"exact": round(lightness, 12)},
        "opacity": 1,
    }


def build_theme(flavor):
    extra = json.loads((ROOT / "native/supplemental-colors.json").read_text())[flavor]
    source = plistlib.loads((ROOT / "themes" / f"Catppuccin {extra['name']}.xccolortheme").read_bytes())
    mapping = json.loads((ROOT / "native/mapping.json").read_text())

    def color(path):
        if path.startswith("supplemental/"):
            return to_oklch(extra[path.split("/", 1)[1]])
        value = source
        for key in path.split("/"):
            value = value[key]
        return to_oklch(legacy_hex(value))

    translucent_roles = {"selectedTextBackgroundColor", "currentLineHighlight"}
    overrides = {
        role: {"colorWithOpacity" if role in translucent_roles else "color": color(path)}
        for role, path in mapping.items()
    }
    return {
        "fileVersion": 1,
        "recipe": {
            "background": {"customColor": color("DVTSourceTextBackground")},
            "colorScheme": "dark" if extra["dark"] else "light",
            "palette": {
                "colorOverrides": overrides,
                "primary": {"custom": color("supplemental/lavender")},
                "secondary": {"custom": color("DVTSourceTextBackground")},
            },
        },
    }


def theme_path(flavor):
    extra = json.loads((ROOT / "native/supplemental-colors.json").read_text())[flavor]
    return ROOT / "themes" / "xcode-27" / f"Catppuccin {extra['name']}.xcworkspacecolortheme"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files without writing.")
    args = parser.parse_args()
    stale = []
    for flavor in FLAVORS:
        path = theme_path(flavor)
        expected = json.dumps(build_theme(flavor), indent=2) + "\n"
        if args.check:
            if not path.exists() or path.read_text() != expected:
                stale.append(path.name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(expected)
            print(f"Generated {path.name}")
    if stale:
        parser.exit(1, "Native themes need regeneration: " + ", ".join(stale) + "\n")
    if args.check:
        print("Native themes are current.")


if __name__ == "__main__":
    main()
