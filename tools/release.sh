#!/bin/bash
# Builds xihdui's DLL (dll/build.sh, in WSL) and packs build/release/xihdui-<version>.zip for a GitHub release.
# Extracted into an Ashita v4 folder, it lands in addons\xihdui. It holds only what may be shared:
#   xihdui.lua, hdui_core.lua, hdui_ui.lua, xihdui-<version>.dll    the addon and its DLL (xihdui's own code, MIT)
#   build.cmd, builder/                                             the build: its Python scripts, Kenney's Input Prompts
#                                                                   (CC0) and the marbled glass ball (CC BY 3.0)
#                                                                   and the HD security token and PlayOnline logo
#                                                                   (Square Enix's, ui/art: ASSETS.md)
#   fonts/README.txt                                                where a player may put font files instead of
#                                                                   installing them
#   README.md, ASSETS.md, TECHNICAL.md, CHANGELOG.md, LICENSE, docs/commands.md, docs/fonts.md
# Nothing else made from the game's files, nothing from a font: each player's build.cmd makes those (README.md,
# ASSETS.md).
# The zip is checked for anything that must not be in it (a .bin, a .tex, a font, fonts/out) before it is kept.
# Then, on Windows: powershell -File tools\release_test.ps1 (unzips it into a clean folder and builds there).
#   bash tools/release.sh
set -e
here="$(cd "$(dirname "$0")/.." && pwd)"
ver="$(sed -n "s/^addon.version *= *'\([^']*\)'.*/\1/p" "$here/addon/xihdui.lua")"
bash "$here/dll/build.sh" "$ver"
mkdir -p "$here/build/release"
zip="$here/build/release/xihdui-$ver.zip"
python3 - "$here" "$ver" "$zip" <<'EOF'
import glob, os, sys, zipfile
here, ver, out = sys.argv[1:]
files = [('addon/xihdui.lua', 'xihdui.lua'), ('addon/hdui_core.lua', 'hdui_core.lua'), ('addon/hdui_ui.lua', 'hdui_ui.lua'),
         (f'dll/xihdui-{ver}.dll', f'xihdui-{ver}.dll'), ('tools/build.cmd', 'build.cmd'),
         ('LICENSE', 'LICENSE'), ('README.md', 'README.md'), ('ASSETS.md', 'ASSETS.md'),
         ('TECHNICAL.md', 'TECHNICAL.md'), ('CHANGELOG.md', 'CHANGELOG.md'),
         ('docs/commands.md', 'docs/commands.md'), ('docs/fonts.md', 'docs/fonts.md'), ('docs/flags.md', 'docs/flags.md')]   # (the README links them)
for pat in ('fonts/*.py', 'ui/*.py', 'tools/*.py', 'ui/prompts/*', 'ui/art/*.png', 'ui/art/badges/*'):
    files += [(os.path.relpath(p, here).replace(os.sep, '/'), 'builder/' + os.path.relpath(p, here).replace(os.sep, '/'))
              for p in sorted(glob.glob(os.path.join(here, pat)))]
files += [('LICENSE', 'builder/LICENSE')]
FONTS_README = ('Fonts xihdui\'s build may use without installing them: put their .ttf or .otf files here, then run\r\n'
                'build.cmd. Nothing in this folder is ever shared; see ASSETS.md for which fonts xihdui uses.\r\n')
banned = ('.bin', '.tex', '.npz', '.ttf', '.otf', '.ttc', '.jpg', '.log', '.dxvk-cache')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for src, name in files:
        assert not name.lower().endswith(banned) and '/out/' not in name and 'captures' not in name, name
        z.write(os.path.join(here, src), 'addons/xihdui/' + name)
    z.writestr('addons/xihdui/builder/VERSION', ver + '\n')
    z.writestr('addons/xihdui/fonts/README.txt', FONTS_README)
print(f'{len(files) + 2} files')
EOF
echo "packed build/release/xihdui-$ver.zip"
