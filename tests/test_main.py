def test_root(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "Inventory Management API"


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_empty_items(client):
    response = client.get("/items")

    assert response.status_code == 200
    assert response.json() == []


def test_create_item(client):
    response = client.post(
        "/items",
        json={"name": "Keyboard", "quantity": 10}
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Keyboard"
    assert data["quantity"] == 10
    assert "id" in data


def test_get_item(client):
    created = client.post(
        "/items",
        json={"name": "Monitor", "quantity": 3}
    ).json()

    response = client.get(f"/items/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


def test_invalid_quantity(client):
    response = client.post(
        "/items",
        json={"name": "Mouse", "quantity": -5}
    )

    assert response.status_code == 422


def test_invalid_name(client):
    response = client.post(
        "/items",
        json={"name": "", "quantity": 5}
    )

    assert response.status_code == 422


def test_item_not_found(client):
    response = client.get("/items/99999")

    assert response.status_code == 404