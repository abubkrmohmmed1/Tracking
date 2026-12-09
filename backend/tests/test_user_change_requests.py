from tests.conftest import login_client
from models import Employee, User


def test_user_can_request_profile_changes_and_admin_can_approve(client, db):
    employee_headers = login_client(client, "employee@test.com")
    submitted = client.post(
        "/api/users/me/change-requests",
        json={
            "name": "Updated Employee",
            "email": "updated.employee@test.com",
            "position": "Senior Developer",
            "phone": "555-0199",
        },
        headers=employee_headers,
    )
    assert submitted.status_code == 200
    request_id = submitted.json()["id"]
    assert submitted.json()["status"] == "pending"

    admin_headers = login_client(client, "admin@test.com")
    listing = client.get("/api/users/change-requests", headers=admin_headers)
    assert listing.status_code == 200
    assert any(item["id"] == request_id for item in listing.json())

    approved = client.put(
        f"/api/users/change-requests/{request_id}/decision",
        json={"approved": True, "notes": "تم التحقق"},
        headers=admin_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert db.query(User).filter_by(id=4).one().name == "Updated Employee"
    employee = db.query(Employee).filter_by(id=2).one()
    assert employee.position == "Senior Developer"
    assert employee.phone == "555-0199"


def test_user_change_request_validation_review_rules_and_authorization(client):
    user_headers = login_client(client, "employee@test.com")
    empty = client.post("/api/users/me/change-requests", json={}, headers=user_headers)
    assert empty.status_code == 400
    assert client.get("/api/users/change-requests", headers=user_headers).status_code == 403

    submitted = client.post(
        "/api/users/me/change-requests",
        json={"name": "Another Name"},
        headers=user_headers,
    )
    request_id = submitted.json()["id"]
    admin_headers = login_client(client, "admin@test.com")
    rejected_without_reason = client.put(
        f"/api/users/change-requests/{request_id}/decision",
        json={"approved": False},
        headers=admin_headers,
    )
    assert rejected_without_reason.status_code == 400

    rejected = client.put(
        f"/api/users/change-requests/{request_id}/decision",
        json={"approved": False, "notes": "يرجى إرفاق مستند داعم"},
        headers=admin_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"


def test_user_cannot_request_another_users_email_or_submit_privileged_fields(client):
    headers = login_client(client, "employee@test.com")
    duplicate_email = client.post(
        "/api/users/me/change-requests",
        json={"email": "admin@test.com"},
        headers=headers,
    )
    assert duplicate_email.status_code == 409

    role_change = client.post(
        "/api/users/me/change-requests",
        json={"role": "admin"},
        headers=headers,
    )
    assert role_change.status_code == 422


def test_admin_cannot_submit_self_profile_change_request(client):
    admin_headers = login_client(client, "admin@test.com")
    submitted = client.post(
        "/api/users/me/change-requests",
        json={"name": "Admin Alias"},
        headers=admin_headers,
    )
    assert submitted.status_code == 403
    assert client.get("/api/users/me/change-requests", headers=admin_headers).status_code == 403


def test_admin_can_edit_existing_user_status(client, db):
    headers = login_client(client, "admin@test.com")
    response = client.put(
        "/api/employees/2",
        json={"is_active": False},
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["user_active"] is False
