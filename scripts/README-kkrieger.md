# Building the archived .kkrieger branch

This builds `werkkzeug3_kkrieger`, the later development branch included in this repository. It is not a reconstruction of the original 96 KiB release executable.

## Requirements and build

Use Windows, Python 3.12 or later, portable MSVC 2019 (14.29) with an x86 target, Windows SDK 10.0.22621.0, and NASM 2.16.03. The tools downloaded for this workspace are already under `.build/tools`.

From the repository directory:

```powershell
python scripts/build-kkrieger.py
```

The result is `.build/kkrieger/kkrieger.exe`. To build and launch:

```powershell
python scripts/build-kkrieger.py --launch
```

If Python is not on PATH, invoke a Python executable by its full path. The build uses the portable tool layout:

- `.build/tools/msvc/VC/Tools/MSVC/<version>/bin/Hostx64/x86/cl.exe`
- `.build/tools/msvc/Windows Kits/10/Include/<version>` and matching libraries
- `.build/tools/nasm/<version>/nasm.exe`

For a new machine, [the portable MSVC downloader](https://gist.github.com/mmozeiko/7f3162ec2988e81e56d5c4e22cde9977) can populate `msvc` when run from `.build/tools` with `--vs 2019 --msvc-version 14.29 --sdk-version 22621 --target x86 --host x64`. It downloads Microsoft packages. NASM is available from [its official download directory](https://www.nasm.us/pub/nasm/releasebuilds/2.16.03/win64/).

## Compatibility work

The build converts the supplied `kkrieger3383.kx` export by adding its missing flags field and widening class IDs, validating the complete data structure before embedding it. It includes the level, music, and sound effects in the executable. No adjacent data file is needed to launch.

The source fixes initialize player data without a configuration dialog, preserve the loader's const pointer type, exclude disabled rendering features and editor dependencies, and enable serialized access to the shared process heap. The build opens an 800 by 600 window and skips the old black-screen wait for Space. Compact MSVC runtime helpers avoid linking the full C runtime.

## Recorded result and limits

The latest successful build is **318,464 bytes (311.00 KiB)**. This is an unpacked executable, including the embedded game data.

Compilation, linking, export-structure validation, and standalone numeric/ABI checks of the runtime helpers passed. The first launch exposed heap corruption during level import. Heap access was corrected and the game rebuilt, but Windows Application Control then blocked the rebuilt executable with WinError 4551. Successful gameplay has not been verified.

The repository's `kkrunchy` packer was also built with `scripts/build-kkrunchy.py`. Windows Application Control blocked running that tool, so no compressed game executable or verified compressed size is available. No security policy was changed.
