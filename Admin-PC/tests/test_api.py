import hashlib
import json
import os


def read_admin_password(server):
    with open(server.ADMIN_PASSWORD_FILE, encoding="utf-8") as f:
        return f.read().strip()


def make_category(client, name, parent_id=None):
    response = client.post("/categories", json={"name": name, "unit": "шт", "tab": 0, "parent_id": parent_id})
    assert response.status_code == 200, response.text
    return response.json()


def item_payload(category_id, **overrides):
    item = {
        "name": "Camera 4MP",
        "category_id": category_id,
        "parameter_value": "4MP",
        "unit": "шт",
        "cost_price": 100,
        "selling_price": 150,
        "mic": 0,
    }
    item.update(overrides)
    return item


# --- First start and login -------------------------------------------------

def test_first_start_creates_admin_with_generated_password(server, client):
    password = read_admin_password(server)

    assert len(password) >= 12
    assert client.post("/login", data={"username": "admin", "password": password}).status_code == 200
    assert client.post("/login", data={"username": "admin", "password": "admin"}).status_code == 401


def test_init_db_is_idempotent(server, client):
    password_before = read_admin_password(server)

    server.init_db()

    assert read_admin_password(server) == password_before
    admins = [u for u in client.get("/users").json() if u["username"] == "admin"]
    assert len(admins) == 1


# --- Catalogue rules: a category holds either subcategories or items -------

def test_category_with_items_cannot_get_subcategories(client):
    category = make_category(client, "Cameras")

    assert client.post("/items", json=item_payload(category["id"])).status_code == 200
    assert client.get(f"/categories/{category['id']}").json()["content_type"] == "items"

    response = client.post("/categories", json={"name": "Sub", "unit": "шт", "tab": 0, "parent_id": category["id"]})
    assert response.status_code == 400


def test_category_with_subcategories_cannot_get_items(client):
    parent = make_category(client, "Equipment")
    make_category(client, "Recorders", parent_id=parent["id"])

    assert client.get(f"/categories/{parent['id']}").json()["content_type"] == "categories"
    assert client.post("/items", json=item_payload(parent["id"])).status_code == 400


def test_item_mic_flag_must_be_0_or_1(client):
    category = make_category(client, "Microphones")

    assert client.post("/items", json=item_payload(category["id"], mic=2)).status_code == 400


# --- Phone sync ------------------------------------------------------------

def test_db_hash_tracks_catalogue_changes(client):
    before = client.get("/db_hash").json()
    make_category(client, "Cables")
    after = client.get("/db_hash").json()

    assert before != after
    assert hashlib.md5(client.get("/download_db").content).hexdigest() == after


def test_missing_db_file_in_config_falls_back_to_default(server):
    with open(server.CONFIG_PATH, "w") as f:
        json.dump({"db_file_path": "Z:/nowhere/back.db"}, f)
    try:
        assert server.resolve_db_path() == os.path.abspath(server.DEFAULT_DB_PATH)
    finally:
        os.remove(server.CONFIG_PATH)


# --- File endpoints stay inside their folders ------------------------------

def test_contract_upload_stays_inside_history_folder(server, client):
    for hostile_name in ("..\\..\\evil.xlsx", "../../evil.xlsx"):
        response = client.post(
            "/upload_contract",
            files={"file": (hostile_name, b"estimate", "application/octet-stream")},
        )

        assert response.status_code == 200
        assert response.json()["filename"] == "evil.xlsx"

    assert os.path.exists(os.path.join(server.CONTRACTS_DIR, "evil.xlsx"))
    assert not os.path.exists(os.path.join(os.path.dirname(server.SERVER_DIR), "evil.xlsx"))


def test_image_download_cannot_read_the_database(server, client):
    response = client.get("/download_img/..%5Cback.db")

    with open(server.DB_PATH, "rb") as f:
        assert response.content != f.read()
