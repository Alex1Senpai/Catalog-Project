"""Settings shared by the desktop app and its embedded API server."""
import os

# The embedded API server binds to this address; phones on the same LAN sync from it.
API_URL = os.environ.get("CATALOG_API_URL", "http://192.168.100.43:8000")

# SQLite database, product images, uploaded estimates and UI settings live here.
DATA_DIR = os.environ.get("CATALOG_DATA_DIR", r"C:\serverShiDari")
