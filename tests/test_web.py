import pytest


@pytest.mark.django_db
def test_index_renders(client):
	response = client.get("/")
	assert response.status_code == 200
	assert b"Positions" in response.content


@pytest.mark.django_db
def test_ohlc_json_contract(client):
	response = client.get("/api/ohlc/spy/")
	assert response.status_code == 200
	assert isinstance(response.json(), list)


@pytest.mark.django_db
def test_position_panel_partial(client):
	response = client.get("/panel/spy/")
	assert response.status_code == 200
	assert b"SPY" in response.content
