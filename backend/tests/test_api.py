"""Integration tests for the HTTP API."""
from __future__ import annotations

from factories import make_application_payload


def test_health_and_seed(client):
    assert client.get("/health").json()["status"] == "ok"
    assert len(client.get("/api/lenders").json()) == 5


def test_rule_type_registry_exposed(client):
    types = client.get("/api/lenders/rule-types").json()
    assert len(types) >= 20
    assert all("rule_type" in t and "params" in t for t in types)


def test_create_get_and_underwrite(client):
    created = client.post("/api/applications", json=make_application_payload())
    assert created.status_code == 201
    app_id = created.json()["id"]
    assert client.get(f"/api/applications/{app_id}").status_code == 200

    run = client.post(f"/api/applications/{app_id}/underwrite")
    assert run.status_code == 201
    body = run.json()
    assert body["status"] == "completed"
    assert len(body["results"]) == 5
    assert any(r["eligible"] for r in body["results"])
    # every result carries its per-criterion breakdown
    assert all("criteria" in r for r in body["results"])


def test_unknown_rule_type_is_rejected(client):
    lender_id = client.get("/api/lenders").json()[0]["id"]
    resp = client.post(
        f"/api/lenders/{lender_id}/rules",
        json={"rule_type": "does_not_exist", "params": {}},
    )
    assert resp.status_code == 400


def test_add_lender_via_api(client):
    resp = client.post(
        "/api/lenders",
        json={"name": "Test Capital", "slug": "test-capital", "description": "x"},
    )
    assert resp.status_code == 201
    lender_id = resp.json()["id"]
    program = {
        "name": "Standard",
        "tier_rank": 1,
        "rules": [{"rule_type": "min_fico", "params": {"min": 600}}],
    }
    assert client.post(f"/api/lenders/{lender_id}/programs", json=program).status_code == 201
    assert len(client.get("/api/lenders").json()) == 6


def test_editing_a_policy_changes_the_outcome(client):
    """Extensibility proof: edit one rule's params and the match result flips."""
    app_id = client.post("/api/applications", json=make_application_payload()).json()["id"]
    before = {
        r["lender_name"]: r
        for r in client.post(f"/api/applications/{app_id}/underwrite").json()["results"]
    }
    assert before["Falcon Equipment Finance"]["eligible"]

    falcon = next(l for l in client.get("/api/lenders").json() if l["name"].startswith("Falcon"))
    detail = client.get(f"/api/lenders/{falcon['id']}").json()
    standard = next(p for p in detail["programs"] if p["name"] == "Standard")
    fico_rule = next(r for r in standard["rules"] if r["rule_type"] == "min_fico")

    patched = client.patch(
        f"/api/lenders/rules/{fico_rule['id']}", json={"params": {"min": 800}}
    )
    assert patched.status_code == 200

    after = {
        r["lender_name"]: r
        for r in client.post(f"/api/applications/{app_id}/underwrite").json()["results"]
    }
    assert not after["Falcon Equipment Finance"]["eligible"]
