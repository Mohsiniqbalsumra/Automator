"""Build Automator.exe with PyInstaller.

Usage:
    pip install pyinstaller
    python build.py

Output: dist/Automator.exe  (~30–60 MB, single-file, no console window)

Pass --clean to wipe build artefacts first.  Pass --debug to enable a
console window so you can see exceptions during early testing.
"""
import argparse
import os
import shutil
import subprocess
import sys


ROOT = os.path.dirname(os.path.abspath(__file__))


def _clean():
    for path in ("build", "dist", "__pycache__"):
        full = os.path.join(ROOT, path)
        if os.path.isdir(full):
            print(f"  removing {full}")
            shutil.rmtree(full, ignore_errors=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--clean", action="store_true",
                   help="Delete build/, dist/, __pycache__/ before building")
    p.add_argument("--debug", action="store_true",
                   help="Build with a console window (helpful for crashes)")
    args = p.parse_args()

    if args.clean:
        print("=== Cleaning ===")
        _clean()

    spec = os.path.join(ROOT, "automator.spec")
    print(f"\n=== Building via {os.path.basename(spec)} ===")
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm"]
    if args.clean:
        cmd.append("--clean")
    cmd.append(spec)
    print(" ", " ".join(cmd))

    try:
        subprocess.run(cmd, check=True, cwd=ROOT)
    except FileNotFoundError:
        print("\n[!] PyInstaller is not installed.  Install it with:\n"
              "    pip install pyinstaller\n")
        sys.exit(2)
    except subprocess.CalledProcessError as ex:
        print(f"\n[!] Build failed with exit code {ex.returncode}.")
        sys.exit(ex.returncode)

    out = os.path.join(ROOT, "dist", "Automator.exe")
    if os.path.isfile(out):
        size_mb = os.path.getsize(out) / (1024 * 1024)
        print(f"\n[+] Built {out}  ({size_mb:.1f} MB)")
        print("    Run it directly — no installer needed.")
    else:
        print("\n[!] Build finished but Automator.exe not found in dist/.")
        sys.exit(3)


if __name__ == "__main__":
    main()
