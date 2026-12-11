from app.middleware.auth import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.services.cache import CacheService


def test_health_endpoint_and_request_id(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert "X-Request-ID" in res.headers
    assert "status" in res.json()


def test_items_requires_auth(client):
    res = client.get("/items/")
    assert res.status_code in (401, 403)


def test_items_pagination_with_auth(auth_client):
    res = auth_client.get("/items/?limit=10&offset=0")
    assert res.status_code == 200
    body = res.json()
    assert body["limit"] == 10
    assert body["offset"] == 0
    assert body["items"][0]["owner"] == "alice"


def test_rbac_blocks_regular_user(auth_client):
    assert auth_client.delete("/items/42").status_code == 403


def test_rbac_allows_admin(admin_client):
    res = admin_client.delete("/items/42")
    assert res.status_code == 200
    assert res.json() == {"deleted": 42, "by": "boss"}


def test_password_hash_and_jwt_roundtrip():
    hashed = hash_password("supersecret123")
    assert verify_password("supersecret123", hashed)
    assert not verify_password("wrong", hashed)

    access = create_access_token("alice", expires_delta_seconds=120, role="admin")
    user = decode_token(access, expected_type="access")
    assert user.username == "alice"
    assert user.role == "admin"

    refresh = create_refresh_token("alice", role="admin")
    refreshed_user = decode_token(refresh, expected_type="refresh")
    assert refreshed_user.username == "alice"


def test_cache_service_memory_fallback():
    svc = CacheService()
    key = svc.make_key("items", {"page": 1})
    svc.set(key, {"ok": True}, ttl_seconds=60)
    assert svc.get(key) == {"ok": True}
    svc.delete(key)
    assert svc.get(key) is None
