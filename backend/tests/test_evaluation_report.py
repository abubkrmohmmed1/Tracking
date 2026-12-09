from datetime import date

from models import Assessment, EmployeeSkill
from tests.conftest import login_client


def test_admin_evaluation_insights_summarize_assessments_and_weighted_gaps(client, db):
    db.add_all([
        Assessment(employee_id=2, type="self", assessment_date=date(2026, 1, 1), total_score=3.0, status="completed"),
        Assessment(employee_id=2, type="manager", assessment_date=date(2026, 1, 2), total_score=4.0, status="completed"),
    ])
    db.commit()

    headers = login_client(client, "admin@test.com")
    response = client.get("/api/reports/evaluation-insights", headers=headers)

    assert response.status_code == 200
    report = response.json()
    assert report["assessed_employee_count"] == 1
    assert report["assessment_count"] == 2
    assert report["average_assessment"] == 3.5
    assert report["assessment_types"]["self"]["average_score"] == 3.0
    assert report["assessment_types"]["manager"]["average_score"] == 4.0
    assert report["skill_gap_count"] == 2
    assert report["priority_counts"]["critical"] == 1
    assert report["top_skill_needs"][0]["skill_name"] == "Python"
    assert report["top_skill_needs"][0]["weighted_gap"] == 6.0
    assert {"r2", "mae", "rmse", "training_source", "training_samples"} <= report["model"].keys()


def test_evaluation_insights_are_admin_only(client):
    for email in ("hr@test.com", "manager@test.com", "employee@test.com"):
        headers = login_client(client, email)
        response = client.get("/api/reports/evaluation-insights", headers=headers)
        assert response.status_code == 403
