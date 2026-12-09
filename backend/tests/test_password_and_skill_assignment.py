from auth import verify_password
from models import Employee, EmployeeSkill, Skill, User
from tests.conftest import login_client


def test_user_changes_own_password_and_must_reauthenticate(client, db):
    headers = login_client(client, "employee@test.com")
    wrong_current = client.put(
        "/api/auth/change-password",
        json={"current_password": "incorrect", "new_password": "secure-pass-123"},
        headers=headers,
    )
    assert wrong_current.status_code == 400

    short_password = client.put(
        "/api/auth/change-password",
        json={"current_password": "123456", "new_password": "short"},
        headers=headers,
    )
    assert short_password.status_code == 422

    changed = client.put(
        "/api/auth/change-password",
        json={"current_password": "123456", "new_password": "secure-pass-123"},
        headers=headers,
    )
    assert changed.status_code == 200
    assert changed.json()["message"]
    assert client.get("/api/auth/me").status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": "employee@test.com", "password": "123456"},
    ).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": "employee@test.com", "password": "secure-pass-123"},
    ).status_code == 200
    assert verify_password("secure-pass-123", db.query(User).filter_by(id=4).one().password_hash)


def test_admin_can_assign_only_selected_skills_and_update_targets(client, db):
    manager_headers = login_client(client, "manager@test.com")
    employee = db.query(Employee).filter_by(id=2).one()

    forbidden = client.put(
        f"/api/employees/{employee.id}/skills",
        json={"skills": [{"skill_id": 2, "target_level": 5}]},
        headers=manager_headers,
    )
    assert forbidden.status_code == 403

    admin_headers = login_client(client, "admin@test.com")
    assigned = client.put(
        f"/api/employees/{employee.id}/skills",
        json={"skills": [{"skill_id": 1, "target_level": 4}]},
        headers=admin_headers,
    )
    assert assigned.status_code == 200
    assert len(assigned.json()) == 1
    assert assigned.json()[0]["skill_id"] == 1
    assert assigned.json()[0]["current_level"] == 2
    assert assigned.json()[0]["target_level"] == 4

    admin_headers = login_client(client, "admin@test.com")
    duplicate = client.put(
        f"/api/employees/{employee.id}/skills",
        json={"skills": [{"skill_id": 1, "target_level": 4}, {"skill_id": 1, "target_level": 5}]},
        headers=admin_headers,
    )
    assert duplicate.status_code == 422

    not_assigned_assessment = client.post(
        "/api/assessments",
        json={"employee_id": employee.id, "type": "manager", "items": [{"skill_id": 2, "score": 4}]},
        headers=login_client(client, "manager@test.com"),
    )
    assert not_assigned_assessment.status_code == 400


def test_new_catalog_skill_is_not_automatically_added_to_every_employee(client, db):
    admin_headers = login_client(client, "admin@test.com")
    response = client.post(
        "/api/skills",
        json={"name": "Cloud Security", "category": "Tech", "max_level": 5, "weight": 1.0},
        headers=admin_headers,
    )
    assert response.status_code == 200
    skill_id = response.json()["id"]
    assert db.query(Skill).filter_by(id=skill_id).one()
    assert db.query(EmployeeSkill).filter_by(skill_id=skill_id).count() == 0
