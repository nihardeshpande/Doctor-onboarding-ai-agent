"""Configuration for pytest tests."""
import sys
from pathlib import Path

# Add the backend directory to path so `app` module can be imported
_backend_dir = Path(__file__).resolve().parent.parent
if str(_backend_dir) not in sys.path:
    sys.path.insert(0, str(_backend_dir))

# Phase 0: quarantine tests for phases not yet implemented.
# Remove these entries when their phase lands.
collect_ignore_glob = ["test_communication_logs.py", "test_workflow.py"]
