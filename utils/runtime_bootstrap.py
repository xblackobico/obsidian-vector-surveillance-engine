from __future__ import annotations

import importlib.util
import subprocess
import sys
from typing import Iterable

PACKAGE_IMPORTS = {
    "pandas-datareader": "pandas_datareader",
    "apscheduler": "apscheduler",
    "yfinance": "yfinance",
}


def ensure_runtime_dependencies(packages: Iterable[str]) -> None:
    missing = []
    for package in packages:
        module_name = PACKAGE_IMPORTS.get(package, package)
        if importlib.util.find_spec(module_name) is None:
            missing.append(package)
    if not missing:
        return
    print(f"[bootstrap] Missing runtime dependencies detected: {', '.join(missing)}")
    for package in missing:
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
            print(f"[bootstrap] Installed {package}")
        except Exception as exc:
            print(f"[bootstrap] Could not auto-install {package}: {exc}")
