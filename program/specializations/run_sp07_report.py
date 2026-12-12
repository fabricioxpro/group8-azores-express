"""run_sp07_report.py : writes your SP07 report (Mac: open with IDLE and press F5; Windows: RUN_SP07_REPORT_Windows.bat)

Same as run_ship_plug.py (same checks, same environment), but it writes the SP07 tables, figures and your Word draft
D9_SP07_draft.docx for YOUR ship, plus SP07_verdict.txt, in specializations/results. About 2 minutes.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv.append("report")
import run_ship_plug

run_ship_plug.main()
