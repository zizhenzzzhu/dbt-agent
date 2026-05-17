from __future__ import annotations

import subprocess
import sys
from pathlib import Path


CHECKS = [
    "check_structure.py",
    "check_model_naming.py",
]


def main() -> int:
    checks_dir = Path(__file__).resolve().parent
    for check in CHECKS:
        result = subprocess.run([sys.executable, str(checks_dir / check)], check=False)
        if result.returncode != 0:
            return result.returncode

    print("All CI checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

