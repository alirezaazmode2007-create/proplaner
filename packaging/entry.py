"""نقطه ورود PyInstaller برای ساخت نسخه .app مک."""
from __future__ import annotations

import os
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PARENT = os.path.dirname(_ROOT)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

from pro_planner.main import main  # noqa: E402

if __name__ == "__main__":
    main()
