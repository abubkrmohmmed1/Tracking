from auth import verify_password
from models import PasswordResetRequest, User
from tests.conftest import login_client


def test_password_reset_request_hides_account_existence_and_admin_issues_one_time_password(client, db):
    unknown = client.post(
        "/api/auth/password-reset-requests",
        json={"email": "unknown@test.com"},
    )
    existing = client.post(
        "/api/auth/password-reset-requests",
        json={"email": "employee@test.com"},
    )
    assert unknown.status_code == existing.status_code == 202
    assert unknown.json() == existing.json()
    assert db.query(PasswordResetRequest).count() == 1

    employee_login = client.post(
        "/api/auth/login",
        json={"email": "employee@test.com", "password": "123456"},
    )
    employee_token = employee_login.cookies.get("access_token")
    headers = login_client(client, "admin@test.com")
    requests = client.get("/api/users/password-reset-requests", headers=headers)
    assert requests.status_code == 200
    reset_request = requests.json()[0]
    assert reset_request["user_email"] == "employee@test.com"
    assert "temporary_password" not in reset_request

    approved = client.put(
        f"/api/users/password-reset-requests/{reset_request['id']}/decision",
        json={"approved": True},
        headers=headers,
    )
    assert approved.status_code == 200
    temporary_password = approved.json()["temporary_password"]
    assert len(temporary_password) >= 8
    employee = db.query(User).filter_by(id=4).one()
    assert verify_password(temporary_password, employee.password_hash)

    assert client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {employee_token}"},
    ).status_code == 401
    login = client.post(
        "/api/auth/login",
        json={"email": "employee@test.com", "password": temporary_password},
    )
    assert login.status_code == 200
    listed_again = client.get("/api/users/password-reset-requests", headers=login_client(client, "admin@test.com"))
    assert listed_again.status_code == 200
    assert "temporary_password" not in listed_again.json()[0]


def test_password_reset_request_requires_admin_review_and_rejection_reason(client):
    client.post("/api/auth/password-reset-requests", json={"email": "employee@test.com"})
    employee_headers = login_client(client, "employee@test.com")
    denied = client.get("/api/users/password-reset-requests", headers=employee_headers)
    assert denied.status_code == 403

    admin_headers = login_client(client, "admin@test.com")
    request_id = client.get("/api/users/password-reset-requests", headers=admin_headers).json()[0]["id"]
    no_reason = client.put(
        f"/api/users/password-reset-requests/{request_id}/decision",
        json={"approved": False},
        headers=admin_headers,
    )
    assert no_reason.status_code == 400

    rejected = client.put(
        f"/api/users/password-reset-requests/{request_id}/decision",
        json={"approved": False, "notes": "تعذر التحقق من الهوية"},
        headers=admin_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert "temporary_password" not in rejected.json()
