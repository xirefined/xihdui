"""The Python a release carries, so a player installs nothing: python.org's embeddable Python for 64-bit Windows with
numpy and Pillow unpacked beside it (their wheels from PyPI). It runs as it is on Windows, and under Wine, Proton or
CrossOver (Linux, macOS), where the game and /xh build run too. Made once into build/python (never committed);
tools/release.sh packs it as the addon's python folder, and build.cmd uses it before any installed Python.
Python (PSF licence), numpy (BSD) and Pillow (MIT-CMU) may be shared; their licence files are kept.
usage: python tools/pybundle.py [--force]"""
import hashlib, io, os, shutil, subprocess, sys, tempfile, urllib.request, zipfile

PY = '3.12.10'                                  # (the last 3.12 with Windows binaries)
WHEELS = ['numpy==1.26.4', 'pillow==12.3.0']    # (numpy 1.26: numpy 2's Windows build calls ucrtbase's crealf, which
                                                #  Wine 9.0 does not have, so it would not run under Wine or Proton 9)
# what each download must be (sha256): the wheels' as PyPI lists them, Python's as fetched from python.org on 2026-11-23.
# A download that differs stops the bundle. A new version: its line here too
SHA256 = {
    'python-3.12.10-embed-amd64.zip': '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3',
    'numpy-1.26.4-cp312-cp312-win_amd64.whl': '08beddf13648eb95f8d867350f6a018a4be2e5ad54c8d8caed89ebca558b2818',
    'pillow-12.3.0-cp312-cp312-win_amd64.whl': 'a2b55dd6b2a4c4b7d87ffa56bdb33fdc5fdb9a462173861a7bc097f17d91cb09',
}
here = os.path.dirname(os.path.abspath(__file__))
out = os.path.join(here, '..', 'build', 'python')
part = out + '.part'          # (made here and renamed when whole: a download that fails leaves no python.exe at out)

def checked(name, data):
    got = hashlib.sha256(data).hexdigest()
    if SHA256.get(name) != got: raise SystemExit(f'{name}: not the file expected (sha256 {got})')
    return data

def main():
    if os.path.exists(os.path.join(out, 'python.exe')) and '--force' not in sys.argv:
        print(f'{out} is made (--force to make it again)'); return
    shutil.rmtree(part, ignore_errors=True); os.makedirs(part)
    url = f'https://www.python.org/ftp/python/{PY}/python-{PY}-embed-amd64.zip'
    print('fetching', url)
    zipfile.ZipFile(io.BytesIO(checked(url.rsplit('/', 1)[1], urllib.request.urlopen(url).read()))).extractall(part)
    site = os.path.join(part, 'Lib', 'site-packages'); os.makedirs(site)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, '-m', 'pip', 'download', '--only-binary=:all:', '--no-deps', '--platform', 'win_amd64',
                        '--python-version', PY.rsplit('.', 1)[0], '--implementation', 'cp', '-d', tmp] + WHEELS, check=True)
        for w in sorted(os.listdir(tmp)):
            print('unpacking', w); zipfile.ZipFile(io.BytesIO(checked(w, open(os.path.join(tmp, w), 'rb').read()))).extractall(site)
    # the embeddable Python reads its path from python3XX._pth only: site-packages added, and the build's own folder
    # (build.py runs its scripts with -I; the path file is all an embeddable Python looks at either way)
    pth = next(f for f in os.listdir(part) if f.endswith('._pth'))
    lines = open(os.path.join(part, pth)).read().splitlines()
    open(os.path.join(part, pth), 'w', newline='\r\n').write('\n'.join([l for l in lines if l.strip() != '#import site'] + ['Lib\\site-packages', 'import site']) + '\n')
    shutil.rmtree(os.path.join(site, 'numpy', 'testing'))     # (nothing a build needs: numpy's test helpers, and every
    for r, ds, _ in os.walk(site):                             # tests folder, whose data files the release refuses)
        for d in [d for d in ds if d == 'tests']:
            shutil.rmtree(os.path.join(r, d)); ds.remove(d)
    shutil.rmtree(out, ignore_errors=True); os.rename(part, out)
    size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(out) for f in fs)
    print(f'made {out}: Python {PY}, {", ".join(WHEELS)}, {size / 1e6:.0f} MB')

if __name__ == '__main__':
    main()
