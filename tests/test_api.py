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


@pytest.mark.parametrize("name", ["payload1", "payload2"])
def test_every_powerplant_appears_in_the_response(client, example_payload, name):
    """Including the ones left off, as response3.json shows."""
    payload = example_payload(name)

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 200
    assert len(response.json()) == len(payload["powerplants"])


def test_an_empty_body_is_rejected(client):
    assert client.post("/productionplan", json={}).status_code == 422


def test_an_unknown_plant_type_is_rejected(client, example_payload):
    payload = example_payload("payload3")
    payload["powerplants"][0]["type"] = "nuclear"

    assert client.post("/productionplan", json=payload).status_code == 422


def test_an_absurd_load_is_rejected_rather_than_overflowing(client, example_payload):
    """Snapping 1e308 MW onto the 0.1 MW grid overflows float arithmetic. The
    contract bounds the value before the domain ever sees it.
    """
    payload = example_payload("payload3") | {"load": 1e308}

    assert client.post("/productionplan", json=payload).status_code == 422


def test_an_impossible_load_is_rejected_with_a_business_message(
    client, example_payload
):
    payload = example_payload("payload3") | {"load": 99_999}

    response = client.post("/productionplan", json=payload)

    assert response.status_code == 422
    assert "cannot match a load" in response.json()["detail"]
