from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_create_item():
    response = client.post(
        "/items",
        json={"name": "Keyboard", "quantity": 10}
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Keyboard"
    assert response.json()["quantity"] == 10

def test_invalid_quantity():
    response = client.post(
        "/items",
        json={"name": "Mouse", "quantity": -5}
    )

    assert response.status_code == 422

def test_item_not_found():
    response = client.get("/items/99999")

    assert response.status_code == 404