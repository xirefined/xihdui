"""The Python a release carries, so a player installs nothing: python.org's embeddable Python for 64-bit Windows with
numpy and Pillow unpacked beside it (their wheels from PyPI). It runs as it is on Windows, and under Wine, Proton or
CrossOver (Linux, macOS), where the game and /xh build run too. Made once into build/python (never committed);
tools/release.sh packs it as the addon's python folder, and build.cmd uses it before any installed Python.
Python (PSF licence), numpy (BSD) and Pillow (MIT-CMU) may be shared; their licence files are kept.
usage: python tools/pybundle.py [--force]"""
import io, os, shutil, subprocess, sys, tempfile, urllib.request, zipfile

PY = '3.12.10'                                  # (the last 3.12 with Windows binaries)
WHEELS = ['numpy==1.26.4', 'pillow==12.3.0']    # (numpy 1.26: numpy 2's Windows build calls ucrtbase's crealf, which
                                                #  Wine 9.0 does not have, so it would not run under Wine or Proton 9)
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'build', 'python')

def main():
    if os.path.exists(os.path.join(out, 'python.exe')) and '--force' not in sys.argv:
        print(f'{out} is made (--force to make it again)'); return
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    url = f'https://www.python.org/ftp/python/{PY}/python-{PY}-embed-amd64.zip'
    print('fetching', url)
    zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url).read())).extractall(out)
    site = os.path.join(out, 'Lib', 'site-packages'); os.makedirs(site)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps', '--platform', 'win_amd64',
                        '--python-version', PY.rsplit('.', 1)[0], '--implementation', 'cp', '-d', tmp] + WHEELS, check=True)
        for w in sorted(os.listdir(tmp)):
            print('unpacking', w); zipfile.ZipFile(os.path.join(tmp, w)).extractall(site)
    # the embeddable Python reads its path from python3XX._pth only: site-packages added, and the build's own folder
    # (build.py runs its scripts with -I; the path file is all an embeddable Python looks at either way)
    pth = next(f for f in os.listdir(out) if f.endswith('._pth'))
    lines = open(os.path.join(out, pth)).read().splitlines()
    open(os.path.join(out, pth), 'w', newline='\r\n').write('\n'.join([l for l in lines if l.strip() != '#import site'] + ['Lib\\site-packages', 'import site']) + '\n')
    shutil.rmtree(os.path.join(site, 'numpy', 'testing'))     # (nothing a build needs: numpy's test helpers, and every
    for r, ds, _ in os.walk(site):                             # tests folder, whose data files the release refuses)
        for d in [d for d in ds if d == 'tests']:
            shutil.rmtree(os.path.join(r, d)); ds.remove(d)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print(f'made {out}: Python {PY}, {", ".join(WHEELS)}, {size / 1e6:.0f} MB')

if __name__ == '__main__':
    main()
