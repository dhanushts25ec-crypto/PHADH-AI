def test_quiz_requires_login(client):
    response = client.get("/quiz/1")
    assert response.status_code in (302, 401)
