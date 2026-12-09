"""Skill upgrade verification and manager approval router."""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models import (
    Employee, EmployeeSkill, Skill, TrainingImpact, User, get_db
)
from schemas import SkillUpgradeDecision, SkillUpgradeOut
from auth import get_current_user
from services.audit_service import log_action
from services.notification_service import send_notification
from services.ml_training_service import retrain_from_verified_outcomes

router = APIRouter(prefix="/api/skill-upgrades", tags=["Skill Upgrades"])


@router.get("/pending", response_model=list[SkillUpgradeOut])
def list_pending_skill_upgrades(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    q = db.query(TrainingImpact).filter(TrainingImpact.status == "pending_approval")
    if user.role == "manager":
        mgr_emp = db.query(Employee).filter(Employee.user_id == user.id).first()
        if not mgr_emp:
            return []
        team_ids = [m.id for m in db.query(Employee).filter(Employee.manager_id == mgr_emp.id).all()]
        q = q.filter(TrainingImpact.employee_id.in_(team_ids))
    elif user.role not in ("admin", "hr"):
        raise HTTPException(status_code=403, detail="صلاحيات غير كافية لمراجعة ترقيات المهارات")

    impacts = q.order_by(TrainingImpact.recorded_date.desc()).all()
    result = []
    for imp in impacts:
        emp = imp.employee
        skill = imp.skill
        result.append(SkillUpgradeOut(
            id=imp.id,
            employee_id=imp.employee_id,
            employee_name=emp.user.name if emp and emp.user else f"Employee #{imp.employee_id}",
            skill_id=imp.skill_id,
            skill_name=skill.name if skill else None,
            previous_level=imp.previous_level,
            new_level=imp.new_level,
            gain=imp.gain,
            proposed_level=imp.proposed_level or imp.new_level,
            predicted_gain=imp.predicted_gain if imp.predicted_gain is not None else imp.gain,
            verified_level=imp.verified_level,
            course_score=imp.course_score,
            status=imp.status,
            manager_notes=imp.manager_notes,
            recorded_date=imp.recorded_date,
        ))
    return result


@router.put("/{impact_id}/decision")
def decide_skill_upgrade(
    impact_id: int,
    decision: SkillUpgradeDecision,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    impact = db.query(TrainingImpact).filter(TrainingImpact.id == impact_id).first()
    if not impact:
        raise HTTPException(status_code=404, detail="سجل أثر التدريب غير موجود")

    emp = impact.employee
    if user.role == "manager":
        mgr_emp = db.query(Employee).filter(Employee.user_id == user.id).first()
        if not mgr_emp or emp.manager_id != mgr_emp.id:
            raise HTTPException(status_code=403, detail="فقط المدير المباشر يمكنه تقييم ترقية مهارة الموظف")
    elif user.role not in ("admin", "hr"):
        raise HTTPException(status_code=403, detail="صلاحيات غير كافية")

    impact.approved_by = user.id
    impact.manager_notes = decision.notes

    if decision.approved:
        if decision.verified_level is None:
            raise HTTPException(status_code=422, detail="يجب إدخال المستوى الفعلي الذي تحقق بعد تقييم المدير")
        emp_skill = db.query(EmployeeSkill).filter(
            EmployeeSkill.employee_id == impact.employee_id,
            EmployeeSkill.skill_id == impact.skill_id
        ).first()
        max_level = (emp_skill.target_level if emp_skill and emp_skill.target_level else None) or (impact.skill.max_level if impact.skill and impact.skill.max_level else 5)
        if decision.verified_level > max_level:
            raise HTTPException(status_code=422, detail=f"المستوى الفعلي يجب ألا يتجاوز {max_level}")
        if decision.verified_level < impact.previous_level:
            raise HTTPException(status_code=422, detail="المستوى الفعلي لا يمكن أن يكون أقل من المستوى السابق في طلب ترقية")
        impact.status = "approved"
        impact.verified_level = decision.verified_level
        impact.verified_at = date.today()
        impact.new_level = decision.verified_level
        impact.gain = round(decision.verified_level - impact.previous_level, 2)
        # Apply the skill level promotion upon verified manager approval
        if not emp_skill:
            emp_skill = EmployeeSkill(
                employee_id=impact.employee_id,
                skill_id=impact.skill_id,
                current_level=decision.verified_level,
                target_level=5,
                assessed_date=date.today()
            )
            db.add(emp_skill)
        else:
            emp_skill.current_level = decision.verified_level
            emp_skill.assessed_date = date.today()

        skill_name = impact.skill.name if impact.skill else "المهارة"
        if emp and emp.user:
            send_notification(
                db,
                user_id=emp.user.id,
                title="تم اعتماد ترقية مستوى مهارة",
                message=f"اعتمد مديرك بعد التقييم مستوى {skill_name} الفعلي عند {decision.verified_level}/5.",
                link="/employee.html"
            )
        log_action(db, user, "approve_skill_upgrade", "training_impact", impact.id, f"اعتماد ترقية مهارة للموظف {emp.id}")
        message = "تم اعتماد المستوى الفعلي وتحديث سجل الموظف"
    else:
        impact.status = "rejected"
        skill_name = impact.skill.name if impact.skill else "المهارة"
        if emp and emp.user:
            send_notification(
                db,
                user_id=emp.user.id,
                title="عدم اعتماد ترقية المهارة",
                message=f"لم يتم اعتماد الترقية التلقائية في {skill_name}. ملاحظة: {decision.notes or 'يُطلب إجراء تقييم عملي جديد'}.",
                link="/employee-assess.html"
            )
        log_action(db, user, "reject_skill_upgrade", "training_impact", impact.id, f"رفض ترقية مهارة: {decision.notes}")
        message = "تم تسجيل رفض الترقية والاحتفاظ بمستوى المهارة الحالي"

    db.commit()
    retraining = retrain_from_verified_outcomes(db) if decision.approved else {"retrained": False, "reason": "لم يعتمد مستوى فعلي"}
    return {"message": message, "status": impact.status, "model_retraining": retraining}
