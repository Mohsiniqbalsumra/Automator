"""Build the Windows installer (AutomatorSetup.exe).

This is the END-TO-END packaging command.  It chains:

    1. PyInstaller   →  dist/Automator.exe         (single-file app)
    2. Inno Setup    →  dist/AutomatorSetup.exe    (installer)

Usage:
    python build_installer.py              # reuse dist/Automator.exe if present
    python build_installer.py --rebuild    # force a fresh PyInstaller build
    python build_installer.py --iscc PATH  # explicit Inno Setup compiler path

Prerequisites (install ONCE):
    1. PyInstaller     →  pip install pyinstaller
    2. Inno Setup 6    →  https://jrsoftware.org/isdl.php
       (the installer auto-detects ISCC.exe in the standard paths;
        pass --iscc if yours lives somewhere else)

What the installer does for the end user:
    - shows your name + version
    - shows the licence (LICENSE.txt) — user must accept to continue
    - lets the user pick the install folder (defaults to Program Files\\Automator)
    - optionally creates a desktop shortcut + Windows-startup shortcut
    - installs Automator.exe + LICENSE.txt into the chosen folder
    - registers an uninstaller in "Add or remove programs"
    - offers to launch Automator immediately

Output: dist/AutomatorSetup.exe — upload this single file to your site.
"""
import argparse
import os
import shutil
import subprocess
import sys


ROOT = os.path.dirname(os.path.abspath(__file__))


def find_iscc(explicit: str = "") -> str:
    """Locate Inno Setup's compiler (ISCC.exe)."""
    if explicit:
        return explicit if os.path.isfile(explicit) else ""
    # PATH first.
    for n in ("ISCC", "iscc"):
        found = shutil.which(n)
        if found:
            return found
    # Standard install paths.
    candidates = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISCC.exe",
        r"C:\Program Files\Inno Setup 5\ISCC.exe",
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return ""


def ensure_app_exe(rebuild: bool):
    exe = os.path.join(ROOT, "dist", "Automator.exe")
    if not rebuild and os.path.isfile(exe):
        size_mb = os.path.getsize(exe) / (1024 * 1024)
        print(f"[+] Reusing existing dist\\Automator.exe ({size_mb:.1f} MB)")
        return exe
    print("=== Step 1/2 — PyInstaller (building dist\\Automator.exe) ===")
    cmd = [sys.executable, os.path.join(ROOT, "build.py")]
    if rebuild:
        cmd.append("--clean")
    try:
        subprocess.run(cmd, check=True, cwd=ROOT)
    except subprocess.CalledProcessError as ex:
        print(f"\n[!] PyInstaller build failed (exit {ex.returncode}).")
        sys.exit(ex.returncode)
    if not os.path.isfile(exe):
        print("\n[!] dist\\Automator.exe wasn't produced by the PyInstaller step.")
        sys.exit(3)
    return exe


def run_inno(iscc: str):
    iss = os.path.join(ROOT, "installer", "installer.iss")
    if not os.path.isfile(iss):
        print(f"[!] installer.iss not found at {iss}")
        sys.exit(4)
    print("\n=== Step 2/2 — Inno Setup (compiling installer.iss) ===")
    print(f"  {iscc} {iss}")
    try:
        subprocess.run([iscc, iss], check=True, cwd=ROOT)
    except subprocess.CalledProcessError as ex:
        print(f"\n[!] Inno Setup failed (exit {ex.returncode}).")
        sys.exit(ex.returncode)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rebuild", action="store_true",
                   help="Force a fresh PyInstaller build of dist/Automator.exe")
    p.add_argument("--iscc", default="",
                   help="Explicit path to ISCC.exe (Inno Setup compiler)")
    args = p.parse_args()

    print(f"[*] Project root: {ROOT}\n")

    # Step 1: dist/Automator.exe
    ensure_app_exe(rebuild=args.rebuild)

    # Step 2: dist/AutomatorSetup.exe
    iscc = find_iscc(args.iscc)
    if not iscc:
        print("\n[!] Inno Setup compiler (ISCC.exe) not found.")
        print("    Install Inno Setup 6 from: https://jrsoftware.org/isdl.php")
        print("    Or pass --iscc <path-to-ISCC.exe>")
        sys.exit(2)
    print(f"[+] Using ISCC: {iscc}")
    run_inno(iscc)

    out = os.path.join(ROOT, "dist", "AutomatorSetup.exe")
    if os.path.isfile(out):
        size_mb = os.path.getsize(out) / (1024 * 1024)
        print(f"\n[+] Built {out}  ({size_mb:.1f} MB)")
        print("    Upload this single file to your site — users run it,")
        print("    accept the licence, pick a folder, done.")
    else:
        print(f"\n[!] Build finished but {out} not found.")
        sys.exit(3)


if __name__ == "__main__":
    main()
