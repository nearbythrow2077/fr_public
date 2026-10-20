"""Build the archived x86 kkrunchy packer with portable MSVC and NASM.

Run this with Windows Python; the toolchain is shared with build-kkrieger.py.
"""
from pathlib import Path
import os
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / '.build/tools'
SOURCE = ROOT / 'kkrunchy'
OUT = ROOT / '.build/kkrunchy'


def run(args, **kwargs):
    result = subprocess.run([str(a) for a in args], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, **kwargs)
    print(result.stdout.decode(errors='replace'), end='', flush=True)
    if result.returncode:
        raise SystemExit(f'{args[0]} failed: {result.returncode}')


compiler = next((TOOLS / 'msvc/VC/Tools/MSVC').glob('*/bin/Hostx64/x86/cl.exe'))
vc = compiler.parents[3]
sdk = TOOLS / 'msvc/Windows Kits/10'
version = sorted((sdk / 'Include').iterdir())[-1].name
env = os.environ.copy()
env['PATH'] = str(compiler.parent) + os.pathsep + env['PATH']
env['INCLUDE'] = os.pathsep.join(str(p) for p in [
    vc / 'include', sdk / 'Include' / version / 'ucrt',
    sdk / 'Include' / version / 'shared', sdk / 'Include' / version / 'um'])
env['LIB'] = os.pathsep.join(str(p) for p in [
    vc / 'lib/x86', sdk / 'Lib' / version / 'ucrt/x86',
    sdk / 'Lib' / version / 'um/x86'])
OUT.mkdir(parents=True, exist_ok=True)
nasm = next((TOOLS / 'nasm').glob('*/nasm.exe'))
for name in ['depacker', 'depack2']:
    run([nasm, '-f', 'bin', '-w-orphan-labels', '-o', OUT / (name + '.bin'),
         SOURCE / (name + '.asm')], cwd=SOURCE)
run([nasm, '-f', 'win32', '-w-orphan-labels', '-o', OUT / 'depacker_a.obj',
     SOURCE / 'depacker_a.asm'], cwd=SOURCE)
run([nasm, '-f', 'win32', '-w-orphan-labels', '-o', OUT / 'incdata.obj',
     '-DPACKNAME="' + (OUT / 'depacker.bin').as_posix() + '"',
     '-DPACKNAME2="' + (OUT / 'depack2.bin').as_posix() + '"',
     SOURCE / 'incdata.asm'], cwd=SOURCE)
ns = {'m': 'http://schemas.microsoft.com/developer/msbuild/2003'}
files = [f.attrib['Include'] for f in ET.parse(SOURCE / 'kkrunchy.vcxproj').findall(
    './/m:ClCompile[@Include]', ns)]
flags = ['/nologo', '/c', '/O2', '/Ob1', '/Oi', '/Oy', '/Gy', '/GF',
         '/MT', '/GS-', '/GR-', '/Zc:forScope-', '/Zc:sizedDealloc-',
         '/Zc:wchar_t-', '/DWIN32', '/DNDEBUG', '/D_CONSOLE',
         '/D_CRT_SECURE_NO_WARNINGS', '/D_CRT_NONSTDC_NO_WARNINGS',
         f'/Fo{OUT}\\']
run([compiler, *flags, *files], cwd=SOURCE, env=env)
exe = OUT / 'kkrunchy.exe'
run([compiler.with_name('link.exe'), '/nologo', '/subsystem:console',
     '/machine:x86', '/opt:ref', '/opt:icf', '/incremental:no',
     '/safeseh:no', '/base:0x600000', f'/out:{exe}',
     *OUT.glob('*.obj'), 'kernel32.lib', 'user32.lib', 'gdi32.lib',
     'advapi32.lib', 'ole32.lib', 'oleaut32.lib', 'uuid.lib'], cwd=SOURCE, env=env)
print(f'Built {exe}: {exe.stat().st_size:,} bytes ({exe.stat().st_size / 1024:.2f} KiB)')
