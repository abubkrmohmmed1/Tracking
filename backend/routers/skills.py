"""Skill library and employee skill profile routes."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from models import Employee, EmployeeSkill, Skill, User, get_db
from schemas import EmployeeSkillAssignmentsUpdate, SkillCreate, SkillOut
from auth import get_current_user, require_role
from services.audit_service import log_action

router = APIRouter(tags=["Skills"])


@router.get("/api/skills", response_model=list[SkillOut])
def list_skills(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [SkillOut.model_validate(s) for s in db.query(Skill).all()]


@router.post("/api/skills", response_model=SkillOut)
def create_skill(
    req: SkillCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin", "hr"))
):
    name = req.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="اسم المهارة مطلوب")
    existing = db.query(Skill).filter(Skill.name == name).first()
    if existing:
        raise HTTPException(status_code=400, detail="المهارة موجودة مسبقاً")

    weight = max(0.5, min(3.0, req.weight or 1.0))
    skill = Skill(
        name=name,
        category=req.category or "تقنية",
        description=req.description,
        max_level=req.max_level or 5,
        weight=weight,
    )
    db.add(skill)
    db.flush()

    log_action(db, user, "create_skill", "skill", skill.id, f"إضافة مهارة: {name} بوزن {weight}")
    db.commit()
    db.refresh(skill)
    return SkillOut.model_validate(skill)


@router.put("/api/employees/{emp_id}/skills")
def update_employee_skills(
    emp_id: int,
    req: EmployeeSkillAssignmentsUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin", "hr")),
):
    employee = db.query(Employee).filter(Employee.id == emp_id).first()
    if not employee:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")

    skill_ids = [item.skill_id for item in req.skills]
    if len(skill_ids) != len(set(skill_ids)):
        raise HTTPException(status_code=422, detail="لا يمكن تكرار المهارة")
    skills = db.query(Skill).filter(Skill.id.in_(skill_ids)).all() if skill_ids else []
    skills_by_id = {skill.id: skill for skill in skills}
    if len(skills_by_id) != len(skill_ids):
        raise HTTPException(status_code=404, detail="إحدى المهارات المحددة غير موجودة")
    for assignment in req.skills:
        if assignment.target_level > (skills_by_id[assignment.skill_id].max_level or 5):
            raise HTTPException(status_code=422, detail="المستوى المستهدف يتجاوز الحد الأقصى للمهارة")

    existing = {
        profile.skill_id: profile
        for profile in db.query(EmployeeSkill).filter(EmployeeSkill.employee_id == emp_id).all()
    }
    selected_ids = set(skill_ids)
    for skill_id, profile in existing.items():
        if skill_id not in selected_ids:
            db.delete(profile)
    for assignment in req.skills:
        profile = existing.get(assignment.skill_id)
        if profile:
            profile.target_level = assignment.target_level
        else:
            db.add(EmployeeSkill(
                employee_id=emp_id,
                skill_id=assignment.skill_id,
                current_level=0,
                target_level=assignment.target_level,
            ))

    log_action(
        db,
        user,
        "update_employee_skills",
        "employee",
        emp_id,
        f"تحديث مهارات الموظف {employee.user.name if employee.user else emp_id}",
    )
    db.commit()
    return get_employee_skills(emp_id, db, user)


@router.get("/api/employees/{emp_id}/skills")
def get_employee_skills(emp_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    emp = db.query(Employee).filter(Employee.id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="الموظف غير موجود")

    # Privacy check
    if user.role == "employee" and emp.user_id != user.id:
        raise HTTPException(status_code=403, detail="غير مصرح لك بعرض مهارات موظف آخر")
    if user.role == "manager":
        manager = db.query(Employee).filter(Employee.user_id == user.id).first()
        if not manager or emp.manager_id != manager.id:
            raise HTTPException(status_code=403, detail="غير مصرح لك بعرض مهارات موظف خارج فريقك")

    emp_skills = db.query(EmployeeSkill).filter(EmployeeSkill.employee_id == emp_id).all()
    result = []
    for es in emp_skills:
        result.append({
            "id": es.id,
            "employee_id": es.employee_id,
            "skill_id": es.skill_id,
            "current_level": es.current_level,
            "target_level": es.target_level,
            "assessed_date": str(es.assessed_date) if es.assessed_date else None,
            "skill_name": es.skill.name if es.skill else None,
            "skill_category": es.skill.category if es.skill else None,
            "weight": getattr(es.skill, "weight", 1.0) if es.skill else 1.0,
        })
    return result
