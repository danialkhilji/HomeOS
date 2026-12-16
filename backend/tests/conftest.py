"""Keep the tests away from your own data.

Without this, the tests would use backend/homeos.db (dropping all its tables after each test)
and write and delete avatars in data/avatars. Everything goes to a temporary folder instead,
which is removed when the test run ends.
"""

import os
import shutil
import tempfile
from pathlib import Path

_TEST_DIR = Path(tempfile.mkdtemp(prefix="homeos-tests-"))

# Must be set before the app is imported, because the database engine is created at import time
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DIR / 'test.db'}"

from app.modules.members import service as members_service

members_service.AVATAR_DIR = _TEST_DIR / "avatars"


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(_TEST_DIR, ignore_errors=True)
