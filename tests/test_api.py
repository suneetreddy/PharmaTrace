import asyncio
import json
from urllib.parse import urlencode
import pytest
import app.main as api
from app.services import Services


def request(method, path, body=None, query=None):
    async def run():
        raw = json.dumps(body).encode() if body is not None else b""
        messages = []
        delivered = False

        async def receive():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": raw, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
                 "method": method, "scheme": "http", "path": path, "raw_path": path.encode(),
                 "query_string": urlencode(query or {}).encode(), "root_path": "",
                 "headers": [(b"content-type", b"application/json")],
                 "client": ("127.0.0.1", 1234), "server": ("localhost", 80)}
        await api.app(scope, receive, send)
        status = next(m["status"] for m in messages if m["type"] == "http.response.start")
        data = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
        return status, json.loads(data) if data else None
    return asyncio.run(run())


@pytest.fixture(autouse=True)
def isolated_api(monkeypatch, factory):
    monkeypatch.setattr(api, "services", Services(factory))


def test_health():
    assert request("GET", "/health") == (200, {"status": "ok"})


def test_system():
    assert request("GET", "/system")[1]["phase"] == 1


def test_dashboard():
    assert request("GET", "/dashboard")[1]["medicines"] == 0


def test_create_manufacturer():
    status, row = request("POST", "/manufacturers", {"code": "M", "name": "Demo"})
    assert status == 201 and row["name"] == "Demo"


def test_duplicate_conflict():
    body = {"code": "M", "name": "Demo"}
    request("POST", "/manufacturers", body)
    assert request("POST", "/manufacturers", body)[0] == 409


def test_missing_record():
    assert request("GET", "/medicines/999")[0] == 404


def test_invalid_input():
    assert request("POST", "/medicines", {"name": ""})[0] == 422


def test_list_filter():
    request("POST", "/manufacturers", {"code": "M", "name": "Demo"})
    assert request("GET", "/manufacturers", query={"q": "absent"}) == (200, [])


def test_verification_history():
    status, result = request("POST", "/verifications", {})
    assert status == 201 and result["outcome"] == "Insufficient information"
    assert len(request("GET", "/verifications")[1]) == 1


def test_medicine_crud():
    _, maker = request("POST", "/manufacturers", {"code": "M", "name": "Demo"})
    status, med = request("POST", "/medicines", {"manufacturer_id": maker["id"], "name": "Sample"})
    assert status == 201
    assert request("PATCH", f"/medicines/{med['id']}", {"name": "Changed"})[1]["name"] == "Changed"
    assert request("DELETE", f"/medicines/{med['id']}")[0] == 204


def test_batch_validation():
    status, _ = request("POST", "/batches", {"medicine_id": 1, "number": "B", "manufactured": "bad"})
    assert status == 422


def test_manufacturer_reference_error():
    assert request("POST", "/medicines", {"manufacturer_id": 999, "name": "Sample"})[0] == 404
