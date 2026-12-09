"""run_sp02.py : runs SP02 (hull, propeller and engine matching of Baseline A) in one go

    Windows: double-click RUN_SP02_Windows.bat
    Mac (and Windows too): open this file with IDLE (right-click > Open With > IDLE) and press F5 (Run > Run Module)
    or, in a terminal, in this folder:  python run_sp02.py

It checks Python (3.10 to 3.14), makes SP02's own environment the first time (the exact versions of numpy, scipy,
matplotlib, python-docx and openpyxl in requirements_sp02.txt, whatever your Python has: Anaconda or other; internet
needed once), runs SP02 (about 1 minute) and opens the draft report.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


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


# SP02's own Python environment, independent of what is installed: in a short local folder of the user (not in this
# folder, which may be long or synced by OneDrive/iCloud), one per Python version, shared by the SP02 packages
ENV = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "PNSO2026_SP02",
                   "py%d%d" % sys.version_info[:2])
REQ = os.path.join(HERE, "requirements_sp02.txt")


def env_python():
    return os.path.join(ENV, "Scripts", "python.exe") if os.name == "nt" else os.path.join(ENV, "bin", "python")


def prepare_env():
    """SP02's own environment (folder PNSO2026_SP02 in your user folder), with the exact versions of requirements_sp02.txt: it never uses or
    changes the packages of your own Python (Anaconda or other). Made once (internet needed, a few minutes); made again
    only if it is broken or the versions change. Returns the Python to run SP02 with."""
    want = open(REQ).read()
    stamp = os.path.join(ENV, "sp02_ready.txt")
    tag = f"{sys.version_info[0]}.{sys.version_info[1]}\n{want}"
    if os.path.exists(stamp) and open(stamp).read() == tag and os.path.exists(env_python()):
        return env_python()
    print("Preparing SP02's own Python environment, once: about 2-5 minutes, the internet is needed ...")
    if os.path.exists(ENV):
        import shutil
        shutil.rmtree(ENV, ignore_errors=True)
    if run([sys.executable, "-m", "venv", ENV]) or not os.path.exists(env_python()):
        stop("Could not make SP02's environment (python -m venv). Ask for help with this message.")
    if run([env_python(), "-m", "pip", "install", "--disable-pip-version-check", "--no-input", "--only-binary", ":all:",
            "-r", REQ]):
        stop("The installation failed (is the internet on?). Run again; if it fails again, send us this window.")
    open(stamp, "w").write(tag)
    print("SP02's environment is ready.\n")
    return env_python()


def main():
    v = sys.version_info
    print(f"SP02 propulsion matching, Baseline A   (Python {v[0]}.{v[1]}.{v[2]})")
    if not (3, 10) <= v[:2] <= (3, 14):
        stop(f"This is Python {v[0]}.{v[1]}. SP02 runs on Python 3.10, 3.11, 3.12, 3.13 or 3.14.\n"
             "Install one from https://www.python.org/downloads/ (Windows: tick 'Add python.exe to PATH')\n"
             "and run again.")
    prog = os.path.dirname(HERE)
    if not all(os.path.exists(os.path.join(prog, f)) for f in ("main.py", "inputs.py", "baseline_A.json")):
        stop("This folder (specializations) must sit INSIDE your program folder, beside main.py, inputs.py and\n"
             "baseline_A.json (the folder hold_capacity of Stages1to4_v5.1.zip). Move it there and run again.")
    py = prepare_env()
    print("Running SP02 (about 1 minute) ...\n")
    if run([py, "-c", "import sp02_propulsion; sp02_propulsion.main()"], cwd=HERE):
        stop("SP02 stopped (the reason is above). If you changed my_design.py, my_inputs.py or inputs.py,\n"
             "check your last change (a block pasted from the explorer must replace the word None).")
    results = os.path.join(HERE, "results")
    doc = os.path.join(results, "D9_SP02_draft.docx")
    print(f"\nDone. Your results are in:\n    {results}\nThe draft report: D9_SP02_draft.docx")
    print("Your design: paste the explorer's 'Copy my design' block into my_design.py in this folder, and run again")
    try:
        if sys.platform.startswith("win"):
            os.startfile(doc)
        elif sys.platform == "darwin":
            subprocess.run(["open", doc])
    except OSError:
        pass
    input("\nPress Enter to close.")


if __name__ == "__main__":
    main()
