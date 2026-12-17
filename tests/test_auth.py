def test_home_page(client):
    assert client.get("/").status_code == 200


def test_register_and_login(client):
    response = client.post("/register", data={
        "name": "Test Student", "email": "student@example.com",
        "password": "password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    response = client.post("/login", data={
        "email": "student@example.com", "password": "password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_health_endpoint_is_public(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
