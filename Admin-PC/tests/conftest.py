import os
import tempfile

import pytest

# backend.server creates its folders and the DB engine at import time,
# so point it at a throwaway folder before anything imports it.
os.environ["CATALOG_DATA_DIR"] = tempfile.mkdtemp(prefix="catalog-tests-")
os.environ.pop("CATALOG_ADMIN_PASSWORD", None)


@pytest.fixture(scope="session")
def server():
    from backend import server as srv

    srv.init_db()
    return srv


@pytest.fixture
def client(server):
    from fastapi.testclient import TestClient

    return TestClient(server.app)
