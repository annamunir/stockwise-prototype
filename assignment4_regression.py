"""Exercise A3 tests with either local provider. Keep generated A3 evidence separate."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BOOT = """
import sys
import ai.adapter as adapter
if sys.argv[1] == 'V2':
    adapter.local = adapter.local_v2
print('local binding', adapter.local.__name__, flush=True)
if sys.argv[2] == 'browser':
    import browser_test
    browser_test.main()
else:
    import pytest
    raise SystemExit(pytest.main(['-vs', *sys.argv[2:]]))
"""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in [
            "ai",
            "business",
            "config",
            "data",
            "templates",
            "static",
            "evidence",
        ]:
            shutil.copytree(
                name, root / name, ignore=shutil.ignore_patterns("__pycache__")
            )
        for f in [*Path(".").glob("*.py"), Path("pytest.ini")]:
            shutil.copy(f, root)
        for version, tests in [
            ("V1", ["test_suite.py", "test_edges.py"]),
            ("V2", ["test_suite.py", "test_edges.py"]),
            ("A4", ["test_assignment4.py"]),
            ("V1", ["browser"]),
            ("V2", ["browser"]),
        ]:
            suffix = "browser" if tests == ["browser"] else "pytest"
            log = Path(f"evidence/assignment4_{version}_{suffix}.txt")
            with log.open("w", encoding="utf8") as out:
                result = subprocess.run(
                    [sys.executable, "-X", "utf8", "-c", BOOT, version, *tests],
                    cwd=root,
                    stdout=out,
                    stderr=subprocess.STDOUT,
                    env={**os.environ, "PYTHONUNBUFFERED": "1"},
                )
            print(log, result.returncode, flush=True)
            result.check_returncode()


if __name__ == "__main__":
    main()
