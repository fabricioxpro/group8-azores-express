"""sp07_stability.py : the SP07 Ship Plug, Ship and Ocean Systems Design 2026 (closed code: loads _compiled/sp07_stability.cpXY.pyc for this Python)"""
import importlib.machinery as _m
import importlib.util as _u
import os as _os
import sys as _s

_f = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "_compiled",
                   "sp07_stability.cp%d%d.pyc" % _s.version_info[:2])
if not _os.path.exists(_f):
    raise SystemExit("the SP07 Ship Plug runs on Python 3.10 to 3.14; this is Python %d.%d. Install one of them from "
                     "https://www.python.org/downloads/ and run again." % _s.version_info[:2])
_l = _m.SourcelessFileLoader(__name__, _f)
_mod = _u.module_from_spec(_u.spec_from_file_location(__name__, _f, loader=_l))
_mod.__file__ = _os.path.abspath(__file__)          # the folder specializations, as for the open code
_s.modules[__name__] = _mod
_l.exec_module(_mod)
