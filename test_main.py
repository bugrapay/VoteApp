import pytest

import main

USER = {"name": "Ada", "surname": "Test", "username": "ada",
        "email": "ada@example.com", "password": "first-pass"}


@pytest.fixture
def app():
    return main.create_app({
        "TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "JWT_SECRET_KEY": "test-key-that-is-at-least-32-bytes"})


@pytest.fixture
def client(app):
    client = app.test_client()
    client.post("/users", json=USER)
    client.post("/users", json={**USER, "username": "bob", "email": "bob@example.com"})
    return client


def login(client, username="ada", password="first-pass"):
    r = client.post("/login", json={"username": username, "password": password})
    return r, {"Authorization": f"Bearer {(r.json or {}).get('access_token')}"}


def test_login_and_password_hashing(client, app):
    assert login(client)[0].status_code == 200
    assert login(client, password="wrong")[0].status_code == 401
    with app.app_context():
        assert main.User.query.first().password_hash != USER["password"]


def test_bad_input(client):
    assert client.post("/users", json={"name": "x"}).status_code == 400
    assert client.post("/users", json=USER).status_code == 409


def test_only_own_account_changes(client):
    assert client.get("/users").status_code == 401
    _, auth = login(client)
    r = client.get("/users", headers=auth)
    assert len(r.json) == 2 and "password" not in r.text and "email" not in r.text
    assert client.patch("/users/2", headers=auth, json={"name": "X"}).status_code == 403
    assert client.delete("/users/2", headers=auth).status_code == 403
    assert client.patch("/users/1", headers=auth, json={"name": "Eda"}).json["name"] == "Eda"


def test_follow_and_unfollow(client):
    _, auth = login(client)
    assert client.post("/users/2/follow").status_code == 401
    assert client.post("/users/1/follow", headers=auth).status_code == 400
    assert client.post("/users/99/follow", headers=auth).status_code == 404
    for _ in range(2):  # following twice is harmless
        assert client.post("/users/2/follow", headers=auth).status_code == 200
    assert client.get("/users/2", headers=auth).json["followers"] == 1
    assert client.get("/users/1", headers=auth).json["following"] == 1
    assert client.delete("/users/2/follow", headers=auth).status_code == 200
    assert client.get("/users/2", headers=auth).json["followers"] == 0


def test_delete_account_removes_follows(client):
    _, auth = login(client)
    client.post("/users/2/follow", headers=auth)
    assert client.delete("/users/1", headers=auth).status_code == 204
    _, bob = login(client, "bob")
    assert client.get("/users/2", headers=bob).json["followers"] == 0
