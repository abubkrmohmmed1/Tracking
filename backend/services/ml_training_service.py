"""Safe retraining from manager-verified training outcomes."""
from sqlalchemy.orm import Session

from ml_model import FEATURE_NAMES, MIN_VERIFIED_TRAINING_SAMPLES, get_impact_model
from models import TrainingImpact


def retrain_from_verified_outcomes(db: Session) -> dict:
    """Train from stored feature snapshots and verified gains only.

    A snapshot prevents future edits to a course or skill target from changing the
    historical training example. The minimum sample and outcome-variation checks
    live in the model as a second line of defense.
    """
    impacts = db.query(TrainingImpact).filter(
        TrainingImpact.status == "approved",
        TrainingImpact.verified_level.isnot(None),
        TrainingImpact.feature_current_level.isnot(None),
        TrainingImpact.feature_gap.isnot(None),
        TrainingImpact.feature_course_level.isnot(None),
        TrainingImpact.feature_duration_hours.isnot(None),
        TrainingImpact.feature_cost.isnot(None),
    ).all()
    rows = [{
        "current_level": impact.feature_current_level,
        "gap": impact.feature_gap,
        "course_level": impact.feature_course_level,
        "duration_hours": impact.feature_duration_hours,
        "cost": impact.feature_cost,
        "level_match": 1 - abs(
            impact.feature_course_level - (impact.feature_current_level + impact.feature_gap / 2)
        ) / 5.0,
        "actual_gain": impact.verified_level - impact.previous_level,
    } for impact in impacts]
    retrained = get_impact_model().train_from_verified_outcomes(rows)
    if retrained:
        return {"retrained": True, "sample_count": len(rows), "training_source": "organization_verified_outcomes"}
    reason = "النتائج المعتمدة غير كافية لإعادة التدريب"
    if len(rows) >= MIN_VERIFIED_TRAINING_SAMPLES:
        reason = "النتائج المعتمدة لا تحتوي تنوعاً كافياً في التحسن"
    return {"retrained": False, "sample_count": len(rows), "minimum_samples": MIN_VERIFIED_TRAINING_SAMPLES, "reason": reason}
