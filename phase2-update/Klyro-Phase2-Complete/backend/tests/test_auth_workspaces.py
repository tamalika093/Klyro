from fastapi.testclient import TestClient
from app.core.config import Settings
from app.main import create_app

def make_client(tmp_path):
    app=create_app(Settings(database_path=str(tmp_path/"auth.db"),geniffy_api_key=None))
    return TestClient(app)

def test_register_login_and_project_membership(tmp_path):
    client=make_client(tmp_path)
    created=client.post("/api/v1/auth/register",json={
        "name":"Owner","email":"owner@example.com","password":"VeryStrongPassword123"
    })
    assert created.status_code==201
    token=created.json()["access_token"]
    headers={"Authorization":f"Bearer {token}"}
    project=client.post("/api/v1/auth/projects",json={"name":"Shared API"},headers=headers)
    assert project.status_code==201
    invite=project.json()["invite_code"]
    second=client.post("/api/v1/auth/register",json={
        "name":"Teammate","email":"teammate@example.com","password":"AnotherStrongPassword123"
    })
    second_headers={"Authorization":f"Bearer {second.json()['access_token']}"}
    assert client.get("/api/v1/auth/projects",headers=second_headers).json()["items"]==[]
    joined=client.post("/api/v1/auth/projects/join",json={"invite_code":invite},headers=second_headers)
    assert joined.status_code==200
    assert joined.json()["id"]==project.json()["id"]
    assert joined.json()["invite_code"] is None
    assert client.get("/api/v1/auth/projects",headers=second_headers).json()["items"][0]["role"]=="member"

def test_private_project_not_visible_to_other_user(tmp_path):
    client=make_client(tmp_path)
    a=client.post("/api/v1/auth/register",json={"name":"A User","email":"a@example.com","password":"StrongPassword123"})
    b=client.post("/api/v1/auth/register",json={"name":"B User","email":"b@example.com","password":"StrongPassword123"})
    project=client.post("/api/v1/auth/projects",json={"name":"Private Project"},headers={"Authorization":f"Bearer {a.json()['access_token']}"})
    response=client.get("/api/v1/memories?project="+project.json()["slug"],headers={"Authorization":f"Bearer {b.json()['access_token']}"})
    assert response.status_code==404

def test_memory_routes_require_authentication(tmp_path):
    client=make_client(tmp_path)
    assert client.get("/api/v1/auth/projects").status_code==401
    assert client.get("/api/v1/memories?project=anything").status_code==401
    assert client.post("/api/v1/intelligence/analyze",json={"problem":"Router path failure","project":"anything"}).status_code==401
