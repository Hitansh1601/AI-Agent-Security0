"""Make tests/obedient.py importable as `tests.obedient` from extra_tests/."""
import sys
from pathlib import Path

# Add the workspace root so that `from tests.obedient import ...` resolves
# to tests/obedient.py.  The workspace root is already on sys.path via
# pyproject.toml's pythonpath setting when pytest is run from there, but
# when pytest collects extra_tests/ in isolation it may not be present yet.
_root = Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
