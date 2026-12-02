# Catalog: offline product catalogue for sales agents

[![CI](https://github.com/Alex1Senpai/Catalog-Project/actions/workflows/ci.yml/badge.svg)](https://github.com/Alex1Senpai/Catalog-Project/actions/workflows/ci.yml)

A Windows admin app with an embedded API server, plus an Android app for agents in the field. Agents browse the catalogue, put together an estimate for equipment and installation work, and export it to Excel. Once the catalogue is synced, the phone needs no network at all.

It was built for a CCTV equipment dealer whose agents prepare installation and commissioning estimates on site, where the internet connection is often unreliable.

## How it works

```mermaid
flowchart LR
    subgraph PC["Admin PC (Windows)"]
        UI["Flet desktop UI<br/>catalogue, users, roles"]
        API["FastAPI server<br/>(embedded, same process)"]
        DB[("SQLite back.db")]
        IMG[["Imgs/"]]
        HIST[["history/<br/>uploaded estimates"]]
        UI -- REST --> API
        API --> DB
        API --> IMG
        API --> HIST
    end

    subgraph Phone["Android app (Flet)"]
        SYNC["Sync on start"]
        LDB[("local copy of back.db")]
        OFF["Offline: login, catalogue,<br/>estimate → .xlsx"]
        SYNC --> LDB --> OFF
    end

    SYNC -- "GET /db_hash" --> API
    SYNC -- "GET /download_db, /download_img/*<br/>(only if the hash changed)" --> API
    OFF -- "POST /upload_contract" --> API
```

1. The admin edits categories, items, prices and photos on the PC. The UI talks to the embedded FastAPI server over HTTP.
2. On start, the phone asks for `/db_hash`. If the hash differs from the last synced one, it downloads the whole SQLite file and the images.
3. From then on the phone works offline:
   - login is checked against the bcrypt hashes in the synced DB;
   - the catalogue is read from local SQLite;
   - estimates are rendered into an `.xlsx` template.

## Design decisions

| Decision | Why |
|---|---|
| The whole SQLite file is the sync unit, with changes detected by hash | One writer (the admin PC), many read-only phones, and a small catalogue. There are no merge conflicts and no sync protocol to maintain. |
| Phones work fully offline, including login | Agents work on installation sites. Password hashes travel with the DB, so phones never need the server after the sync. |
| The API server is embedded in the desktop app | The shop has one PC. Starting the program starts the server, so there is nothing else to install or administer. |
| A category holds either subcategories or items, never both | Keeps navigation on a phone screen simple. The API enforces it through `content_type` (`default` → `categories` / `items`). |
| Estimates are filled into an Excel template | The shop keeps its own estimate form and can change the layout in Excel, without touching code. |
| No default admin password | On first start the server creates `admin` with a generated password (or one from `CATALOG_ADMIN_PASSWORD`) and writes it to a file for the first login. |

## Repository layout

```
Admin-PC/
  main.py              desktop app entry point; starts the API server in a background thread
  backend/server.py    FastAPI app: users, roles, categories, items, images, phone sync
  pages/, plugins/     Flet UI
  tests/               API tests (pytest)
Android/
  src/main.py          sync, offline login, navigation
  src/bdinit.py        local SQLite access and schema checks
  src/pages/           catalogue, items, estimate calculator
  src/backend/SHABLON/ Excel template for estimates
```

## Running the admin app

```bat
cd Admin-PC
pip install -r requirements.txt
set CATALOG_API_URL=http://<LAN IP of this PC>:8000
python main.py
```

On the first start the server creates the `admin` user. Its password is in `<data dir>\initial_admin_password.txt`, and the login screen shows the path. Change the password after logging in, then delete the file.

| Variable | Default | Meaning |
|---|---|---|
| `CATALOG_API_URL` | `http://192.168.100.43:8000` | Address the API server binds to. Phones connect to it, so use the PC's LAN address. |
| `CATALOG_DATA_DIR` | `C:\serverShiDari` | Holds the database, images, uploaded estimates and UI settings. |
| `CATALOG_ADMIN_PASSWORD` | not set | Password for the first `admin` account. If unset, a password is generated. |

## Building the Android app

Set `SERVER_IP` and `SERVER_PORT` at the top of `Android/src/main.py` to the admin PC's address, then run:

```bash
cd Android
flet build apk
```

## Tests

```bash
cd Admin-PC
pip install -r requirements-dev.txt
pytest
```

The tests run against a temporary data folder and cover:

- first-start admin creation, which is idempotent;
- the subcategories-or-items rule;
- item validation;
- the sync contract: `/db_hash` changes on edits and matches the bytes served by `/download_db`;
- file endpoints that cannot read or write outside their folders.

## Known limitations

- **The API has no request authentication.** It is designed for a trusted shop LAN. Before exposing it further, it needs token auth on write endpoints and `/download_db`, plus HTTPS.
- **Every phone receives the full database**, including password hashes. That is acceptable for a small team of trusted agents; a per-role export would remove it.
- **The server address on Android is set at build time.**
- **Phone-side schema changes are handled in `bdinit.py`** (it adds missing columns). The Alembic setup in `backend/alembic` is not complete.

## Stack

Python · FastAPI · SQLAlchemy · SQLite · Flet (Flutter) for Windows and Android · bcrypt · openpyxl · aiohttp
