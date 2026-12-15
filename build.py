r"""build.py - builds the program into release\OfficeArchive and checks it.

Run from the ArchiveApp folder:   .venv\Scripts\python build.py

- Builds with PyInstaller (--onedir, no console window) using this Python, so Device Guard is happy.
- PyInstaller writes into build\stage first. Only then are the program's own files in
  release\OfficeArchive replaced (OfficeArchive.exe, _internal\, README.md, profile.json, ...).
  The data folder, config.ini and anything else in release\OfficeArchive are NEVER touched, so the
  built program can be updated in place while its data\ folder sits next to it.
- Refuses to run while OfficeArchive.exe is open.
- Runs the built .exe with --selftest at the end.
"""
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "OfficeArchive"
OUT = HERE / "release"
APP = OUT / NAME
STAGE = HERE / "build" / "stage"
HIDDEN = ["webserver", "waitress", "flask", "jinja2", "markupsafe", "werkzeug", "openpyxl",
          "pytesseract", "selftest", "winstartup", "thumbs"]
EXTRAS = ("profile.json", "README.md")                  # copied next to the .exe
NEVER_TOUCH = {"data", "config.ini", "backups"}         # user data next to the program: kept as it is


def program_running():
    if not sys.platform.startswith("win"):
        return False
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {NAME}.exe", "/NH"],
                         capture_output=True, text=True).stdout
    return f"{NAME}.exe".lower() in out.lower()


def _remove(path):
    """Delete one program file or folder (read-only flags cleared first)."""
    def unlock(func, p, exc):
        Path(p).chmod(0o666)
        func(p)
    if path.is_dir():
        shutil.rmtree(path, onexc=unlock)
    else:
        path.chmod(0o666)
        path.unlink()


def install(staged):
    """Replace the program files in APP with the freshly built ones. Returns the names replaced."""
    names = [p.name for p in staged.iterdir()] + ["selftest_result.txt", "config.ini.example"]
    bad = [n for n in names if n in NEVER_TOUCH]
    if bad:                                              # checked before anything is changed
        raise SystemExit(f"Refusing to install: the build contains {bad}, which is user data.")
    APP.mkdir(parents=True, exist_ok=True)
    replaced = []
    for name in names:
        target = APP / name
        if target.exists():
            _remove(target)
        src = staged / name
        if src.is_dir():
            shutil.copytree(src, target)
        elif src.is_file():
            shutil.copy2(src, target)
        else:
            continue
        replaced.append(name)
    return replaced


def main():
    if subprocess.run([sys.executable, "-m", "PyInstaller", "--version"], capture_output=True).returncode != 0:
        raise SystemExit("PyInstaller is not installed for this Python. Run: .venv\\Scripts\\python -m pip install pyinstaller")
    if program_running():
        raise SystemExit(f"{NAME}.exe is running. Close it first, then build again.")
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--windowed",
           "--name", NAME, "--distpath", str(STAGE), "--workpath", str(HERE / "build"),
           "--specpath", str(HERE / "build"), "--paths", str(HERE),
           "--collect-submodules", "waitress"]
    for mod in HIDDEN:
        cmd += ["--hidden-import", mod]
    cmd.append(str(HERE / "app.py"))
    print("Building... (this takes a few minutes)")
    if subprocess.run(cmd, cwd=str(HERE)).returncode != 0:
        raise SystemExit("The build failed. Read the messages above and tell me the last lines.")

    staged = STAGE / NAME
    for extra in EXTRAS:
        if (HERE / extra).is_file():
            shutil.copy2(HERE / extra, staged / extra)
        else:
            print(f"Note: {extra} not found next to build.py, so it was not copied.")
    (staged / "config.ini.example").write_text(
        "; Copy this file to config.ini (same folder as OfficeArchive.exe) to keep your data somewhere else.\n"
        "[paths]\ndata_dir = C:\\OfficeArchiveData\n", encoding="utf-8")

    if program_running():
        raise SystemExit(f"{NAME}.exe was started during the build. Close it, then build again.")
    kept = [p.name for p in APP.iterdir() if p.name in NEVER_TOUCH] if APP.is_dir() else []
    install(staged)
    if kept:
        print("Kept as they were: " + ", ".join(kept))

    exe = APP / f"{NAME}.exe"
    result = APP / "selftest_result.txt"
    result.unlink(missing_ok=True)
    print("\nRunning the self-test of the built program...")
    try:
        subprocess.run([str(exe), "--selftest"], timeout=300)
    except subprocess.TimeoutExpired:
        raise SystemExit("The self-test did not finish in 5 minutes.")
    if not result.is_file():
        raise SystemExit("The built program did not write selftest_result.txt, so it could not start. "
                         "Run it by hand and read app.log in its data folder.")
    text = result.read_text(encoding="utf-8")
    print(text)
    print(f"Built: {APP}")
    sys.exit(0 if "SELF-TEST PASSED" in text else 1)


if __name__ == "__main__":
    main()
