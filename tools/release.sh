#!/bin/bash
# Builds xihdui's DLL (dll/build.sh, in WSL) and packs build/release/xihdui-<version>.zip for a GitHub release, and
# xihdui-<version>-windower.zip beside it. Extracted into an Ashita v4 folder (or a Windower 4 folder, the Windower
# one), it lands in addons\xihdui. Windower's has the files windower/MANIFEST lists (its entry as xihdui.lua, its host,
# and the Lua the two loaders share, its DLL xihdui-<version>-windower.dll) in place of Ashita's addon files and DLL;
# the rest is the same. They hold only what may be shared:
#   xihdui.lua, xh_app.lua, xh_host_ashita.lua, xh_cdef.lua, xh_core.lua, xh_ui.lua, xiupdate.lua, xireport.lua, xihdui-<version>.dll  the addon and its DLL (xihdui's own code, MIT)
#   build.cmd, builder/                                             the build: its Python scripts, xihdui's own pictures
#                                                                   (ui/art and every folder in it), Kenney's Input Prompts
#                                                                   (CC0) and the marbled glass ball (CC BY 3.0)
#                                                                   and the HD security token and PlayOnline logo
#                                                                   (Square Enix's, ui/art: ASSETS.md)
#   python/                                                         Python for 64-bit Windows with numpy and Pillow
#                                                                   (tools/pybundle.py; PSF, BSD, MIT-CMU licences): a
#                                                                   player installs nothing, and it runs under Wine too
#   builder/fonts/free                                              the free fonts (SIL Open Font License, GUST Font
#                                                                   License), their licences beside them
#   fonts/README.txt                                                where a player may put font files instead of
#                                                                   installing them
#   README.md, ASSETS.md, TECHNICAL.md, CHANGELOG.md, LICENSE, docs/*.md (every relative link in them checked: one to a
#   file not in the zip stops the packing)
# Nothing else made from the game's files, no font but those, nothing made from a font: each player's build.cmd makes those (README.md,
# ASSETS.md).
# The zip is checked for anything that must not be in it (a .bin, a .tex, another font, fonts/out) before it is kept.
# Then, on Windows: powershell -File tools\release_test.ps1 (unzips it into a clean folder and builds there).
#   bash tools/release.sh
set -e
here="$(cd "$(dirname "$0")/.." && pwd)"
ver="$(python3 "$here/tools/xiver.py" current)"
# Only a release as made is packed (by the "prepare release" workflow: docs/RELEASING.md): nothing waiting in changes/,
# and the changelog's newest section this version's
python3 "$here/tools/xiver.py" packable || exit 1
python3 "$here/tools/assetaudit.py" art fonts docs      # (every picture and font shipped recorded, ASSETS.md in step: else no zip)
bash "$here/dll/build.sh" "$ver"
# (on GitHub's runner, .github/workflows/release.yml, the release makes the bundled Python itself; its downloads are
# checked against the hashes in tools/pybundle.py)
if [ -n "$XIREFINED_CI" ] && [ ! -f "$here/build/python/python.exe" ]; then python3 "$here/tools/pybundle.py"; fi
[ -f "$here/build/python/python.exe" ] || { echo "no build/python: run python tools/pybundle.py (on Windows) first"; exit 1; }
mkdir -p "$here/build/release"
zip="$here/build/release/xihdui-$ver.zip"
python3 - "$here" "$ver" "$zip" <<'EOF'
import glob, os, sys, zipfile
here, ver, out = sys.argv[1:]
ashita = [('addon/xihdui.lua', 'xihdui.lua'), ('addon/xh_app.lua', 'xh_app.lua'), ('addon/xh_host_ashita.lua', 'xh_host_ashita.lua'), ('addon/xh_cdef.lua', 'xh_cdef.lua'), ('addon/xh_core.lua', 'xh_core.lua'), ('addon/xh_ui.lua', 'xh_ui.lua'), ('addon/xiupdate.lua', 'xiupdate.lua'), ('addon/xireport.lua', 'xireport.lua'),
          (f'dll/xihdui-{ver}.dll', f'xihdui-{ver}.dll')]
# (Windower's: windower/MANIFEST's files, each by its own name in the addon folder)
windower = [(l.strip().replace('{ver}', ver), os.path.basename(l.strip().replace('{ver}', ver)))
            for l in open(os.path.join(here, 'windower', 'MANIFEST'), encoding='utf-8') if l.strip()]
files = [('tools/build.cmd', 'build.cmd'), ('tools/try.cmd', 'try.cmd'), ('CONTRIBUTING.md', 'CONTRIBUTING.md'),
         ('LICENSE', 'LICENSE'), ('README.md', 'README.md'), ('ASSETS.md', 'ASSETS.md'),
         ('TECHNICAL.md', 'TECHNICAL.md'), ('CHANGELOG.md', 'CHANGELOG.md'),
         ]
files += [(os.path.relpath(p, here).replace(os.sep, '/'),) * 2 for p in sorted(glob.glob(os.path.join(here, 'docs', '*.md')))]   # (the README and ASSETS.md link them)
clone_only = {n + '.py' for n in ('dev', 'work', 'release', 'regress', 'review', 'sharecap', 'newcase', 'native', 'suite', 'fontmatch', 'xiver', 'test_xiver', 'gatestamp', 'test_gatestamp')}
# (ui/art's pictures in every folder under it: the crests' folder was once left out, and every player got the game's)
for pat in ('fonts/*.py', 'fonts/*.json', 'ui/*.py', 'tools/*.py', 'ui/prompts/*', 'ui/art/**/*.png', 'tools/asset_scores.json'):
    files += [(os.path.relpath(p, here).replace(os.sep, '/'), 'builder/' + os.path.relpath(p, here).replace(os.sep, '/'))
              for p in sorted(glob.glob(os.path.join(here, pat), recursive=True)) if os.path.basename(p) not in clone_only]
# every committed file of the art folders is packed, but those the build never reads
import subprocess
UNREAD = {'ui/art/question_flat.svg'}      # (ui/question_mark.py writes it beside question_flat.png, which the build reads)
r = subprocess.run(['git', '-C', here, 'ls-files', 'ui/art', 'ui/prompts'], capture_output=True, text=True)
tracked = r.stdout.split('\n') if r.returncode == 0 else [os.path.relpath(p, here).replace(os.sep, '/') for d in ('ui/art', 'ui/prompts')
                                                           for p in glob.glob(os.path.join(here, d, '**', '*'), recursive=True) if os.path.isfile(p)]
left = sorted(set(t for t in tracked if t) - {s for s, _ in files} - UNREAD)
if left: sys.exit('not packed, though the build may read them: ' + ', '.join(left) + ' (tools/release.sh: pack them, or say why not in UNREAD)')
files += [('LICENSE', 'builder/LICENSE')]
free = [(os.path.relpath(p, here).replace(os.sep, '/'), 'builder/' + os.path.relpath(p, here).replace(os.sep, '/')) for p in sorted(glob.glob(os.path.join(here, 'fonts', 'free', '*')))]
files += free   # (the free fonts, unchanged, each with its licence: recorded in tools/asset_registry.py, BUNDLED)
# every relative link in the packed Markdown files is to a packed file (or the fonts folder the zip makes)
import re
names = {n for _, n in files} | {'fonts/README.txt'}
for src, name in files:
    if not name.endswith('.md'): continue
    for link in re.findall(r'\]\(([^)#\s]+)', open(os.path.join(here, src), encoding='utf-8').read()):
        if re.match(r'[a-z]+:', link): continue
        target = os.path.normpath(os.path.join(os.path.dirname(name), link)).replace(os.sep, '/').rstrip('/')
        if target not in names and not any(n.startswith(target + '/') for n in names):
            sys.exit(f'{name} links {link}, which is not in the zip')
FONTS_README = ('Fonts xihdui\'s build may use without installing them: put their .ttf or .otf files here, then run\r\n'
                'build.cmd. Nothing in this folder is ever shared; see ASSETS.md for which fonts xihdui uses.\r\n')
banned = ('.bin', '.tex', '.npz', '.ttf', '.otf', '.ttc', '.jpg', '.log', '.dxvk-cache')
def pack(out, own):
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for src, name in own + files:
            assert (not name.lower().endswith(banned) or (src, name) in free) and '/out/' not in name and 'captures' not in name, name
            z.write(os.path.join(here, src), 'addons/xihdui/' + name)
        z.writestr('addons/xihdui/builder/VERSION', ver + '\n')
        z.writestr('addons/xihdui/fonts/README.txt', FONTS_README)
        py, npy = os.path.join(here, 'build', 'python'), 0       # (the bundled Python, tools/pybundle.py: as it was made)
        for r, _, fs in os.walk(py):
            for f in fs:
                z.write(os.path.join(r, f), 'addons/xihdui/python/' + os.path.relpath(os.path.join(r, f), py).replace(os.sep, '/')); npy += 1
    print(f'{os.path.basename(out)}: {len(own) + len(files) + 2} files, and {npy} of the bundled Python')
pack(out, ashita)
pack(out.replace('.zip', '-windower.zip'), windower)
EOF
echo "packed build/release/xihdui-$ver.zip and xihdui-$ver-windower.zip"
