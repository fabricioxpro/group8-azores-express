"""run_ship_plug.py : writes your ship for the SP07 Loading Computer (my_ship.json)

    Windows: double-click RUN_SHIP_PLUG_Windows.bat
    Mac (and Windows too): open this file with IDLE (right-click > Open With > IDLE) and press F5 (Run > Run Module)
    or, in a terminal, in this folder:  python run_ship_plug.py

It checks Python (3.10 to 3.14), makes its own environment the first time (the exact versions of numpy, scipy,
matplotlib, python-docx and openpyxl in requirements_shipplug.txt, whatever your Python has: Anaconda or other;
internet needed once), reads your program and my_ship.py, and writes my_ship.json (about 2 minutes).
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASELINE = "baseline_A.json"
REPORT = "report" in sys.argv[1:]            # run_sp07_report.py: the same, but it writes the SP07 report instead


def run(cmd, cwd=None):
    """Run cmd and show its output line by line here (in a terminal window or in IDLE alike). Returns the exit code."""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         env=dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8"), errors="replace")
    for line in p.stdout:
        print(line, end="", flush=True)
    return p.wait()


def stop(msg):
    print("\n" + msg)
    input("\nPress Enter to close.")
    sys.exit(1)


# The Ship Plug's own Python environment, independent of what is installed: in a short local folder of the user (not in
# this folder, which may be long or synced by OneDrive/iCloud), one per Python version
ENV = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "PNSO2026_SHIPPLUG",
                   "py%d%d" % sys.version_info[:2])
REQ = os.path.join(HERE, "requirements_shipplug.txt")


def env_python():
    return os.path.join(ENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(ENV, "bin", "python")


def prepare_env():
    """The environment (folder PNSO2026_SHIPPLUG in your user folder), with the exact versions of requirements_shipplug.txt:
    it never uses or changes the packages of your own Python. Made once (internet needed, a few minutes)."""
    want = open(REQ).read()
    stamp = os.path.join(ENV, "shipplug_ready.txt")
    tag = f"{sys.version_info[0]}.{sys.version_info[1]}\n{want}"
    if os.path.exists(stamp) and open(stamp).read() == tag and os.path.exists(env_python()):
        return env_python()
    print("Preparing the Ship Plug's own Python environment, once: about 2-5 minutes, the internet is needed ...")
    if os.path.exists(ENV):
        import shutil
        shutil.rmtree(ENV, ignore_errors=True)
    if run([sys.executable, "-m", "venv", ENV]) or not os.path.exists(env_python()):
        stop("Could not make the environment (python -m venv). Ask for help with this message.")
    if run([env_python(), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--only-binary", ":all:",
            "-r", REQ]):
        stop("The installation failed (is the internet on?). Run again; if it fails again, send us this window.")
    open(stamp, "w").write(tag)
    print("The environment is ready.\n")
    return env_python()


def main():
    v = sys.version_info
    print(("SP07 report   " if REPORT else "SP07 Ship Plug   ") + f"(Python {v[0]}.{v[1]}.{v[2]})")
    if not (3, 10) <= v[:2] <= (3, 14):
        stop(f"This is Python {v[0]}.{v[1]}. The Ship Plug runs on Python 3.10, 3.11, 3.12, 3.13 or 3.14.\n"
             "Install one from https://www.python.org/downloads/ (Windows: tick 'Add python.exe to PATH')\n"
             "and run again.")
    prog = os.path.dirname(HERE)
    if not all(os.path.exists(os.path.join(prog, f)) for f in ("main.py", "inputs.py", BASELINE)):
        stop("This folder (specializations) must sit INSIDE your program folder, beside main.py, inputs.py and\n"
             f"{BASELINE}. Move it there and run again.")
    py = prepare_env()
    print("Building your report: the loading conditions, the checks, the figures and the Word draft (about 2 minutes) ...\n"
          if REPORT else "Building your ship and its loading conditions (about 2 minutes) ...\n")
    code = "import sys; sys.argv=['report_sp07.py']; import report_sp07; report_sp07.main()" if REPORT else \
        "import export_ship; export_ship.main()"
    if run([py, "-c", code], cwd=HERE):
        stop("The Ship Plug stopped (the reason is above). If you changed my_ship.py or inputs.py, check your last\n"
             "change. If the message is not clear, send us a screenshot of this window.")
    if REPORT:
        print("\nDone. Your report is in the folder:\n    " + os.path.join(HERE, "results") +
              "\nopen D9_SP07_draft.docx (your draft) and SP07_verdict.txt (the one-page verdict).")
        input("\nPress Enter to close.")
        return
    out = os.path.join(HERE, "my_ship.json")
    print(f"\nDone. Your ship is in:\n    {out}")
    print("Now open the SP07 Loading Computer on your group page, press 'Load my ship' and choose this file.")
    input("\nPress Enter to close.")


if __name__ == "__main__":
    main()
