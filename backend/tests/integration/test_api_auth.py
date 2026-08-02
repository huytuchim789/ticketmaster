from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert isinstance(body["cache"]["healthy"], bool)
    assert set(body["cache"]["stats"]) == {
        "detail_hits",
        "detail_misses",
        "list_hits",
        "list_misses",
    }


def test_register_and_me_with_bearer(client: TestClient) -> None:
    email = "api-tests@example.com"
    resp = client.post(
        "/api/v1/auth/register",
        json={"name": "API Tests", "email": email, "password": "secret123"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["token"]
    assert body["user"]["email"] == email

    token = body["token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == email


def test_duplicate_email_is_409_conflict_shape(client: TestClient) -> None:
    email = "dup@example.com"
    client.post(
        "/api/v1/auth/register",
        json={"name": "First", "email": email, "password": "secret123"},
    )
    resp = client.post(
        "/api/v1/auth/register",
        json={"name": "Second", "email": email, "password": "secret123"},
    )
    assert resp.status_code == 409
    assert resp.json() == {"detail": "Email already exists"}


def test_bad_login_is_401_unauthorized_shape(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "wrongpass"},
    )
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Invalid credentials"}


def test_me_without_bearer_is_401(client: TestClient) -> None:
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Missing bearer token"}


def test_me_with_invalid_token_is_401(client: TestClient) -> None:
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-valid-token"})
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Invalid or expired token"}


def test_validation_error_is_single_detail_shape(client: TestClient) -> None:
    resp = client.post("/api/v1/auth/register", json={"email": "not-an-email"})
    assert resp.status_code == 422
    body = resp.json()
    assert isinstance(body["detail"], str)


def test_unknown_path_is_json_404(client: TestClient) -> None:
    resp = client.get("/api/v1/does-not-exist")
    assert resp.status_code == 404
    assert "detail" in resp.json()
