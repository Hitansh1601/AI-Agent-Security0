"""Root conftest: keep tests/ on sys.path so the existing tests can still
use `from obedient import ...` after tests/__init__.py was added.
"""
import sys
from pathlib import Path

_tests_dir = str(Path(__file__).parent / "tests")
if _tests_dir not in sys.path:
    sys.path.insert(0, _tests_dir)
