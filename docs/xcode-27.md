# Xcode 27 native workspace themes

Xcode 27 introduced Appearance themes that extend across the workspace. The native `.xcworkspacecolortheme` files under [themes/xcode-27](../themes/xcode-27/) encode exact Catppuccin sRGB colors in Xcode's OKLCH representation, with 38 explicit overrides and solid backgrounds. Fonts, sizes, line spacing and cursor shape remain separate settings.

## Installation

1. Copy your preferred native flavor files into `~/Library/Developer/Xcode/UserData/FontAndColorThemes/`, creating the folder if needed. Back up existing files with the same names before replacing them.
2. Open **Xcode → Settings → Appearance → Theme → Choose…**. Select **Light** for Latte or **Dark** for Frappé, Macchiato or Mocha. Separate themes can be assigned for each appearance.
3. If the new files are not listed, restart Xcode when convenient. In the tested 27.1 build they appeared without a restart.

Use direct file copying for these native files. Xcode 27.0's **Import…** workflow was observed interpreting a native file as a classic theme and substituting default colors. That workflow is appropriate for the existing legacy `.xccolortheme` files instead. Legacy files remain available for older Xcode versions.

## Compatibility measurements

On **2026-09-23**, all four legacy themes from revision `e3816a60caaf9889b81866924fd6ef0a4e2ad571` were imported in **Xcode 27.1 (27A9269)** on **macOS 27.2 (26B5091g)**. Colors were enabled; fonts/line spacing and cursor shape were disabled. Xcode converted them to native recipes with 33 explicit overrides, and the resulting colors differed from the source palette.

| Flavor | Source background | Converted background | Source text | Imported text | Native text |
| --- | --- | --- | --- | --- | --- |
| Latte | `#EFF1F5` | `#F2F4F7` | `#4C4F69` | `#5E637C` | `#4C4F69` |
| Frappé | `#303446` | `#3F4458` | `#C6D0F5` | `#D0DAF7` | `#C6D0F5` |
| Macchiato | `#24273A` | `#30354B` | `#CAD3F5` | `#D4DCF7` | `#CAD3F5` |
| Mocha | `#1E1E2E` | `#28293C` | `#CDD6F4` | `#D6DFF6` | `#CDD6F4` |

Converted backgrounds were decoded from Xcode's saved OKLCH recipes. Imported and native text colors were also read from Appearance's hex controls. The cause of the import conversion has not been isolated, and these results should not be generalized to every build. The [recorded values](xcode-27-import-results.json) distinguish decoded files from UI spot checks.

All four native files loaded, with exact Plain Text and Debugger colors. Latte was checked in Light appearance; its keyword, attribute, string, regex, number, character, link, preprocessor, macro and type-declaration controls also matched. Frappé's classic import initially displayed Standard; explicitly choosing its imported entry loaded the correct converted theme. Testing used distinct filenames to avoid replacing existing themes.

These are loading and Appearance preview checks, not complete workspace visual certification. Console output, rendered documentation, diagnostics, search, navigation, inactive windows, automatic appearance switching and language-specific token classification still need broader review. The legacy font import option was not tested.

## Mapping and limitations

The native mapping preserves directly corresponding legacy assignments: Text for plain text/declarations/variables, Overlay 2 for comments, Mauve for keywords, Teal for attributes/preprocessors, Green for strings/characters, Pink for regex, Peach for numbers/constants, Blue for functions/macros/links, and Yellow for types. The editor cursor uses Subtext 0. Background, current line, selection and invisibles use Base, Surface 0, Surface 1 and Surface 2 respectively.

Native additions include Green/Red diff colors, explicit comment emphasis and type/member fallbacks. The single Debugger role uses the legacy prompt's Green as an approximation. Lavender and Base seed additional Xcode-generated foreground/background treatments. These derived workspace surfaces are not independent exact palette overrides.

The [coverage manifest](../native/coverage.json) classifies all 104 leaf settings in each legacy theme:

| Disposition | Count | Scope |
| --- | ---: | --- |
| Direct colors | 31 | 26 syntax assignments and 5 editor surfaces; checked against original RGB values. |
| Merged categories | 4 | Regex subcategories have one exposed native Regex role. |
| Approximation | 1 | Console prompt Green is used for the native Debugger role. |
| Separate typography | 40 | Editor, console and markup fonts are not part of the native color recipe. |
| No direct control verified | 27 | Seven console colors, ten rendered-markup colors, seven scrollbar colors, block dimming, MARK and inline documentation code. |
| Metadata | 1 | Legacy format version. |

A classified setting is not necessarily reproduced. Rendered markup is different from source documentation comments, and diff colors do not guarantee scrollbar-marker parity. No unsupported legacy keys are inserted into the native recipe. The tests verify values and coverage; they cannot prove every language's runtime token classification.

## Generation and tests

Python 3.9+ is sufficient; the native generator has no third-party dependencies. Shared colors are read directly from the existing Whiskers-generated legacy files, so their assignments remain the source of truth.

```sh
whiskers xcode.tera
python3 scripts/generate_native.py
python3 scripts/generate_native.py --check
python3 -m unittest discover -s tests -v
```

`native/mapping.json` maps native roles to legacy fields. Only Lavender (foreground seed) and Red (diff deletion), which are not available as corresponding legacy fields, come from [supplemental-colors.json](../native/supplemental-colors.json). Those values are pinned to the [Catppuccin palette at 07d02aa](https://github.com/catppuccin/palette/tree/07d02aa110ef9eb7e7427afca5c73ba9cf7f8ebd). The existing Whiskers check remains in place; a separate native check validates generation, coverage and exact RGB output.

The generator recovers 8-bit RGB values from the legacy six-decimal channels, converts sRGB to OKLCH and rounds to twelve decimals for reproducible macOS/Linux output. Tests compare all direct assignments with the legacy files, check metadata and wrapper types, and require every legacy setting to have an explicit disposition. They never touch the active Xcode theme folder or preferences.

This implementation is adapted from [kylereddoch/catppuccin-xcode](https://github.com/kylereddoch/catppuccin-xcode/tree/a4974c441a3ff048584b8299d6e914b129a7adce), with the original generator/test MIT notice preserved in [native/LICENSE](../native/LICENSE). The generated themes are byte-identical to that tested revision. The [original comparison report](https://github.com/kylereddoch/catppuccin-xcode/blob/a4974c441a3ff048584b8299d6e914b129a7adce/docs/UPSTREAM-COMPATIBILITY.md) contains further context for [issue #22](https://github.com/catppuccin/xcode/issues/22).
