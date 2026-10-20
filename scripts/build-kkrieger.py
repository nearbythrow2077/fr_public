"""Build the archived .kkrieger branch with portable MSVC and NASM."""
from pathlib import Path
import argparse
import importlib.util
import os
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / '.build/tools'
SOURCE = ROOT / 'werkkzeug3_kkrieger'
OUT = ROOT / '.build/kkrieger'

def run(args, **kwargs):
    result = subprocess.run([str(a) for a in args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kwargs)
    print(result.stdout.decode(errors='replace'), end='', flush=True)
    if result.returncode:
        raise SystemExit(f'{args[0]} failed: {result.returncode}')

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--launch', action='store_true')
args = parser.parse_args()
compiler = next((TOOLS / 'msvc/VC/Tools/MSVC').glob('*/bin/Hostx64/x86/cl.exe'))
vc = compiler.parents[3]
sdk = TOOLS / 'msvc/Windows Kits/10'
version = sorted((sdk / 'Include').iterdir())[-1].name
env = os.environ.copy()
env['PATH'] = str(compiler.parent) + os.pathsep + env['PATH']
env['INCLUDE'] = os.pathsep.join(str(p) for p in [vc/'include', sdk/'Include'/version/'ucrt', sdk/'Include'/version/'shared', sdk/'Include'/version/'um'])
env['LIB'] = os.pathsep.join(str(p) for p in [vc/'lib/x86', sdk/'Lib'/version/'ucrt/x86', sdk/'Lib'/version/'um/x86'])
OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location('converter', ROOT/'scripts/convert-kkrieger-export.py')
converter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(converter)
(OUT/'game.kx').write_bytes(converter.convert((SOURCE/'data/kkrieger3383.kx').read_bytes()))
(OUT/'game.asm').write_text(f'bits 32\nsection .rdata\nglobal _EmbeddedGameData\n_EmbeddedGameData: incbin "{(OUT / "game.kx").as_posix()}"\n')
nasm = next((TOOLS/'nasm').glob('*/nasm.exe'))
cwd = SOURCE/'player_kkrieger'
run([nasm, '-f', 'win32', '-w-label-orphan', '-o', OUT/'_viruz2a.obj', SOURCE/'_viruz2a.asm'], cwd=cwd)
run([nasm, '-f', 'win32', '-w-label-orphan', '-o', OUT/'game.obj', OUT/'game.asm'], cwd=cwd)
run([nasm, '-f', 'win32', '-o', OUT/'runtime.obj', ROOT/'scripts/kkrieger-runtime.asm'], cwd=cwd)
files = [f.attrib['RelativePath'] for f in ET.parse(cwd/'player_kkrieger.vcproj').iter('File') if f.attrib['RelativePath'].endswith('.cpp') and not f.attrib['RelativePath'].endswith('material20.cpp')]
files += ['..\\materials\\materialdirect.cpp']
flags = ['/nologo','/c','/O1','/Ob1','/Oi','/Oy','/Gy','/GS-','/GR-','/Zc:forScope-','/Zc:sizedDealloc-','/arch:IA32','/fp:precise','/Zc:wchar_t-','/DDIRECTSOUND_VERSION=0x0800','/DWIN32','/DNDEBUG','/D_WINDOWS','/DKKRIEGER','/DKKRIEGER_EMBED_DATA','/DsPLAYER_FULLSCREEN=0','/DWAITFORKEY=0','/I..','/I..\\materials',f'/FI{cwd / "kkrieger_config.hpp"}',f'/Fo{OUT}\\']
run([compiler, *flags, *files], cwd=cwd, env=env)
run([compiler.with_name('link.exe'), '/nologo','/subsystem:windows','/machine:x86','/entry:WinMainCRTStartup','/nodefaultlib','/opt:ref','/opt:icf','/incremental:no',f'/map:{OUT / "kkrieger.map"}','/safeseh:no','/base:0x800000','/dynamicbase:no',f'/out:{OUT / "kkrieger.exe"}', *OUT.glob('*.obj'), 'kernel32.lib','user32.lib','gdi32.lib','advapi32.lib','ole32.lib','oleaut32.lib','uuid.lib','winmm.lib','dxguid.lib'], cwd=cwd, env=env)
exe = OUT/'kkrieger.exe'
print(f'Built {exe}: {exe.stat().st_size:,} bytes ({exe.stat().st_size/1024:.2f} KiB)')
if args.launch:
    process = subprocess.Popen([str(exe)], cwd=OUT)
    print(f'Launched PID {process.pid}')
