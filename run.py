#!/usr/bin/env python3
"""Convenience launcher so you can run the auditor without installing it.

    python run.py https://example.com

(Equivalent to installing with `pip install -e .` and running `seo-auditor`.)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from seo_auditor.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
