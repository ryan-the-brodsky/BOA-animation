"""The film machine and the person tool. Start with Night.md, the command is night.py."""
import sys as _sys
from pathlib import Path as _Path

if str(_Path(__file__).resolve().parents[1]) not in _sys.path:
    _sys.path.append(str(_Path(__file__).resolve().parents[1]))
try:
    import cutsafe                                             # one shape that Skia cannot cut does not stop a print
except ImportError:                                            # no skia here: whoever draws will hear it
    pass
