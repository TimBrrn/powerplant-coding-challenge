"""The HTTP contract, exercised over the real example payloads."""

import pytest
from fastapi.testclient import TestClient

from powerplant.api.app import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_payload3_returns_the_published_expected_response(client, example_payload):
    """Byte-for-byte equality with the response Engie ships with the challenge."""
    response = client.post("/productionplan", json=example_payload("payload3"))

    assert response.status_code == 200
    assert response.json() == example_payload("response3")


@pytest.mark.parametrize("name", ["payload1", "payload2", "payload3"])
def test_every_example_payload_is_served_and_balances(client, example_payload, name):
    payload = example_payload(name)

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(payload["powerplants"])
    assert sum(round(item["p"] * 10) for item in body) == round(payload["load"] * 10)


def test_payload2_honours_the_pmin_of_the_second_gas_plant(client, example_payload):
    body = client.post("/productionplan", json=example_payload("payload2")).json()
    produced = {item["name"]: item["p"] for item in body}

    assert produced["gasfiredbig1"] == 380.0
    assert produced["gasfiredbig2"] == 100.0


def test_an_empty_body_is_rejected(client):
    assert client.post("/productionplan", json={}).status_code == 422


def test_an_unknown_plant_type_is_rejected(client, example_payload):
    payload = example_payload("payload3")
    payload["powerplants"][0]["type"] = "nuclear"

    assert client.post("/productionplan", json=payload).status_code == 422


def test_an_impossible_load_is_rejected_with_a_business_message(
    client, example_payload
):
    payload = example_payload("payload3") | {"load": 99_999}

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 422
    assert "cannot match a load" in response.json()["detail"]


def test_every_response_carries_a_correlation_id(client, example_payload):
    response = client.post("/productionplan", json=example_payload("payload3"))

    assert response.headers["x-request-id"]