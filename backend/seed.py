"""Seed realistic Arabic demo data with weighted skills, notifications, and approval workflows."""
from datetime import date, datetime, timezone
from database import Base, engine, SessionLocal, setup_database_triggers
from models import (
    AIRecommendation, Assessment, AssessmentItem, Course,
    CourseFavorite, CourseReview, Department, Employee,
    EmployeeSkill, Notification, Skill, TrainingEnrollment,
    TrainingImpact, TrainingPlan, User
)
from auth import hash_password


def seed():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    setup_database_triggers(engine)
    db = SessionLocal()

    # ── Departments ──
    depts = [
        Department(id=1, name="حجوزات الطيران", description="قسم حجز وإصدار تذاكر الطيران وإدارة بيانات المسافرين"),
        Department(id=2, name="حجوزات الفنادق والسياحة", description="قسم أنظمة حجز الفنادق وإدارة الرحلات والبرامج السياحية"),
        Department(id=3, name="خدمة العملاء", description="قسم التعامل مع العملاء ومعالجة الشكاوى وتقديم الدعم قبل السفر وأثناءه"),
        Department(id=4, name="المحاسبة وإدارة الإيرادات", description="إعداد الفواتير ومتابعة الإيرادات والمصروفات والتقارير المالية"),
        Department(id=5, name="التسويق الإلكتروني", description="التسويق عبر Facebook وInstagram وتصميم الإعلانات السياحية وجذب العملاء"),
        Department(id=6, name="العلاقات السياحية واللغات", description="التواصل مع العملاء الأجانب وكتابة رسائل الحجز والتأكيد"),
        Department(id=7, name="القيادة والإدارة", description="إدارة فرق العمل والتخطيط واتخاذ القرارات وإدارة الوقت والأزمات"),
        Department(id=8, name="الموارد البشرية", description="إدارة وتدريب وتطوير كوادر شركة الأفق للسفر والسياحة"),
        Department(id=9, name="التأشيرات والاستشارات", description="متابعة إجراءات التأشيرات وتقديم استشارات السفر"),
        Department(id=10, name="تنظيم الرحلات السياحية", description="تنظيم الرحلات الداخلية والخارجية للأفراد والمؤسسات"),
    ]
    db.add_all(depts)
    db.flush()

    # ── Users ──
    pwd = hash_password("123456")
    additional_managers = [
        ("منى عبدالرحمن", "finance-manager@alofuq.com", 4, "مديرة المحاسبة وإدارة الإيرادات"),
        ("ياسر محمود", "operations-manager@alofuq.com", 2, "مدير حجوزات الفنادق والسياحة"),
        ("ريم مصطفى", "support-manager@alofuq.com", 3, "مديرة خدمة العملاء"),
        ("طارق حسن", "marketing-manager@alofuq.com", 5, "مدير التسويق الإلكتروني"),
        ("ليلى عمر", "management-manager@alofuq.com", 7, "مديرة القيادة والإدارة"),
    ]
    additional_staff = [
        ("عبدالله يوسف", "محاسب إيرادات"),
        ("مها سعيد", "محللة تقارير مالية"),
        ("مصطفى علي", "مسؤول إعداد فواتير"),
        ("هدى إبراهيم", "أخصائية حسابات سفر"),
        ("سامي أحمد", "منسق حجوزات فنادق"),
        ("داليا محمود", "معدة برامج سياحية"),
        ("وليد عمر", "مشرف رحلات سياحية"),
        ("سلمى حسن", "أخصائية حجوزات وتأشيرات"),
        ("إياد خالد", "ممثل خدمة عملاء"),
        ("رنا يوسف", "أخصائية معالجة شكاوى"),
        ("مازن علي", "مشرف دعم مسافرين"),
        ("نور محمد", "أخصائية تواصل وإقناع"),
        ("باسم طارق", "أخصائي تسويق رقمي"),
        ("عبير سمير", "مصممة إعلانات سياحية"),
        ("فادي جلال", "مسؤول جذب عملاء عبر الإنترنت"),
        ("جنى مصطفى", "منسقة حملات سياحية"),
        ("زياد أنور", "مشرف فرق العمل"),
        ("نهى عادل", "منسقة تخطيط وإدارة أزمات"),
        ("رامي فؤاد", "منسق رحلات خارجية"),
        ("بسمة كمال", "أخصائية تواصل مع العملاء الأجانب"),
    ]
    users = [
        User(id=1, name="أحمد علي", email="admin@alofuq.com", password_hash=pwd, role="admin"),
        User(id=2, name="فاطمة إبراهيم", email="hr@alofuq.com", password_hash=pwd, role="hr"),
        User(id=3, name="خالد أحمد", email="manager@alofuq.com", password_hash=pwd, role="manager"),
        User(id=4, name="أمل حسن", email="employee@alofuq.com", password_hash=pwd, role="employee"),
        User(id=5, name="سارة حسن", email="sara@alofuq.com", password_hash=pwd, role="employee"),
        User(id=6, name="محمد عبدالله", email="mohammed@alofuq.com", password_hash=pwd, role="employee"),
        User(id=7, name="نورا خالد", email="noura@alofuq.com", password_hash=pwd, role="employee"),
        User(id=8, name="عمر حسين", email="omar@alofuq.com", password_hash=pwd, role="employee"),
        User(id=9, name="منيف بواهو", email="muneef@alofuq.com", password_hash=pwd, role="employee"),
        User(id=10, name="حسن الجس", email="hassan@alofuq.com", password_hash=pwd, role="employee"),
        User(id=11, name="مدير الأراتي", email="arati@alofuq.com", password_hash=pwd, role="manager"),
    ]
    users.extend(
        User(id=12 + index, name=name, email=email, password_hash=pwd, role="manager")
        for index, (name, email, _, _) in enumerate(additional_managers)
    )
    users.extend(
        User(
            id=17 + index,
            name=name,
            email=f"staff{index + 1:02d}@alofuq.com",
            password_hash=pwd,
            role="employee",
        )
        for index, (name, _) in enumerate(additional_staff)
    )
    db.add_all(users)
    db.flush()

    # ── Employees ──
    employees = [
        Employee(id=1, user_id=1, department_id=8, position="مدير النظام", hire_date=date(2020, 1, 15)),
        Employee(id=2, user_id=2, department_id=8, position="مدير الموارد البشرية", hire_date=date(2019, 6, 1)),
        Employee(id=3, user_id=3, department_id=1, position="مدير قسم حجوزات الطيران", hire_date=date(2018, 3, 20)),
        Employee(id=4, user_id=4, department_id=1, manager_id=3, position="أخصائية حجز طيران (Amadeus/Sabre)", hire_date=date(2022, 9, 1)),
        Employee(id=5, user_id=5, department_id=2, manager_id=3, position="منسقة حجوزات فنادق ورحلات", hire_date=date(2021, 4, 10)),
        Employee(id=6, user_id=6, department_id=1, manager_id=3, position="مسؤول إصدار وتعديل التذاكر", hire_date=date(2023, 1, 5)),
        Employee(id=7, user_id=7, department_id=5, manager_id=3, position="مصممة إعلانات وتسويق سياحي", hire_date=date(2022, 7, 15)),
        Employee(id=8, user_id=8, department_id=3, manager_id=3, position="ممثل خدمة عملاء", hire_date=date(2023, 3, 1)),
        Employee(id=9, user_id=9, department_id=6, position="أخصائي تواصل مع العملاء الأجانب", hire_date=date(2021, 11, 20)),
        Employee(id=10, user_id=10, department_id=3, position="مسؤول دعم المسافرين", hire_date=date(2022, 2, 1)),
        Employee(id=11, user_id=11, department_id=10, position="مدير تنظيم الرحلات السياحية", hire_date=date(2019, 8, 10)),
    ]
    employees.extend(
        Employee(
            id=12 + index,
            user_id=12 + index,
            department_id=department_id,
            position=position,
            hire_date=date(2021 + index % 5, 1 + index % 12, 1 + index % 27),
        )
        for index, (_, _, department_id, position) in enumerate(additional_managers)
    )
    employees.extend(
        Employee(
            id=17 + index,
            user_id=17 + index,
            department_id=4 + index % 5,
            manager_id=12 + index // 4,
            position=position,
            hire_date=date(2022 + index % 4, 1 + index % 12, 1 + index % 27),
        )
        for index, (_, position) in enumerate(additional_staff)
    )
    db.add_all(employees)
    db.flush()

    # ── Skills with Weights ──
    skills = [
        Skill(id=1, name="أنظمة حجز الطيران (Amadeus / Sabre)", category="أنظمة الحجز", description="حجز وإصدار تذاكر الطيران، تعديل وإلغاء الحجوزات، وإدارة بيانات المسافرين.", weight=2.0),
        Skill(id=2, name="خدمة العملاء", category="المهارات الناعمة", description="التعامل مع العملاء، معالجة الشكاوى، ومهارات الإقناع والتواصل.", weight=1.8),
        Skill(id=3, name="حجوزات الفنادق والسياحة", category="السياحة والفنادق", description="أنظمة حجز الفنادق، إدارة الرحلات السياحية، وإعداد البرامج السياحية.", weight=1.8),
        Skill(id=4, name="الحاسوب وMicrosoft Office", category="تقنية المكاتب", description="Excel لإدارة الحجوزات والحسابات، Word لإعداد التقارير، PowerPoint للعروض السياحية.", weight=1.5),
        Skill(id=5, name="التسويق الإلكتروني", category="التسويق", description="التسويق عبر Facebook وInstagram، تصميم الإعلانات السياحية، وجذب العملاء عبر الإنترنت.", weight=1.6),
        Skill(id=6, name="المحاسبة وإدارة الإيرادات", category="المالية", description="إعداد الفواتير، متابعة الإيرادات والمصروفات، وإعداد التقارير المالية.", weight=2.0),
        Skill(id=7, name="اللغة الإنجليزية للسياحة", category="لغات", description="مصطلحات السفر والطيران، التواصل مع العملاء الأجانب، وكتابة رسائل الحجز والتأكيد.", weight=1.8),
        Skill(id=8, name="القيادة والإدارة", category="الإدارة", description="إدارة فرق العمل، التخطيط واتخاذ القرارات، وإدارة الوقت والأزمات.", weight=1.6),
    ]
    db.add_all(skills)
    db.flush()

    # ── Employee Skills ──
    emp_skills = [
        # أمل حسن - أخصائية حجز طيران
        EmployeeSkill(employee_id=4, skill_id=1, current_level=2, target_level=5, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=2, current_level=2, target_level=4, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=3, current_level=4, target_level=5, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=4, current_level=4, target_level=5, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=5, current_level=3, target_level=4, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=6, current_level=3, target_level=4, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=7, current_level=1, target_level=4, assessed_date=date(2026, 9, 15)),
        EmployeeSkill(employee_id=4, skill_id=8, current_level=2, target_level=4, assessed_date=date(2026, 9, 15)),
        # سارة حسن
        EmployeeSkill(employee_id=5, skill_id=1, current_level=3, target_level=5),
        EmployeeSkill(employee_id=5, skill_id=2, current_level=4, target_level=5),
        EmployeeSkill(employee_id=5, skill_id=3, current_level=2, target_level=4),
        EmployeeSkill(employee_id=5, skill_id=4, current_level=3, target_level=5),
        EmployeeSkill(employee_id=5, skill_id=5, current_level=2, target_level=4),
        # محمد عبدالله
        EmployeeSkill(employee_id=6, skill_id=1, current_level=4, target_level=5),
        EmployeeSkill(employee_id=6, skill_id=2, current_level=3, target_level=5),
        EmployeeSkill(employee_id=6, skill_id=3, current_level=4, target_level=5),
        EmployeeSkill(employee_id=6, skill_id=7, current_level=2, target_level=4),
        EmployeeSkill(employee_id=6, skill_id=8, current_level=3, target_level=5),
        # منيف
        EmployeeSkill(employee_id=9, skill_id=7, current_level=2, target_level=5),
        EmployeeSkill(employee_id=9, skill_id=8, current_level=1, target_level=4),
        EmployeeSkill(employee_id=9, skill_id=5, current_level=3, target_level=5),
        # خالد أحمد (المدير)
        EmployeeSkill(employee_id=3, skill_id=1, current_level=4, target_level=5),
        EmployeeSkill(employee_id=3, skill_id=7, current_level=4, target_level=5),
        EmployeeSkill(employee_id=3, skill_id=8, current_level=3, target_level=5),
    ]
    for staff_index in range(len(additional_staff)):
        employee_id = 17 + staff_index
        for skill_id in range(1, 9):
            current_level = (staff_index + skill_id) % 4 + 1
            target_level = 5 if skill_id in {1, 3, 6, 7} else 4
            emp_skills.append(EmployeeSkill(
                employee_id=employee_id,
                skill_id=skill_id,
                current_level=current_level,
                target_level=target_level,
                assessed_date=date(2026, 9, 15),
            ))
    db.add_all(emp_skills)
    db.flush()

    # Add comparable self and manager assessments for every generated demo employee.
    assessment_id = 3
    for staff_index in range(len(additional_staff)):
        employee_id = 17 + staff_index
        manager_id = 12 + staff_index // 4
        profiles = {
            profile.skill_id: profile.current_level
            for profile in db.query(EmployeeSkill).filter(EmployeeSkill.employee_id == employee_id).all()
        }
        for assessment_type, assessor_id, offset in (
            ("self", employee_id, 0),
            ("manager", manager_id, 1),
        ):
            skill_scores = [max(1, min(5, profiles[skill_id] + offset)) for skill_id in range(1, 7)]
            assessment = Assessment(
                id=assessment_id,
                employee_id=employee_id,
                assessor_id=assessor_id,
                type=assessment_type,
                assessment_date=date(2026, 9, 15 + staff_index % 14),
                total_score=round(sum(skill_scores) / len(skill_scores), 1),
                status="completed",
            )
            db.add(assessment)
            db.flush()
            db.add_all([
                AssessmentItem(
                    assessment_id=assessment_id,
                    skill_id=skill_id,
                    score=score,
                    notes="تقييم تجريبي لموظفي شركة الأفق للسفر والسياحة",
                )
                for skill_id, score in enumerate(skill_scores, start=1)
            ])
            assessment_id += 1

    # ── Courses ──
    courses = [
        Course(id=1, title="دورة أنظمة حجز الطيران (Amadeus / Sabre)", description="حجز وإصدار تذاكر الطيران، تعديل وإلغاء الحجوزات، إدارة بيانات المسافرين.", skill_id=1, level=3, duration_hours=35, provider="Amadeus Training", type="online", cost=200),
        Course(id=2, title="دورة خدمة العملاء", description="التعامل مع العملاء، معالجة الشكاوى، مهارات الإقناع والتواصل.", skill_id=2, level=2, duration_hours=20, provider="معهد خدمة العملاء", type="workshop", cost=100),
        Course(id=3, title="دورة حجوزات الفنادق والسياحة", description="أنظمة حجز الفنادق، إدارة الرحلات السياحية، إعداد البرامج السياحية.", skill_id=3, level=3, duration_hours=30, provider="سياحة آي دي", type="online", cost=150),
        Course(id=4, title="دورة الحاسوب وMicrosoft Office", description="Excel لإدارة الحجوزات والحسابات، Word لإعداد التقارير، PowerPoint للعروض السياحية.", skill_id=4, level=2, duration_hours=25, provider="Microsoft Academy", type="online", cost=90),
        Course(id=5, title="دورة التسويق الإلكتروني", description="التسويق عبر Facebook وInstagram، تصميم الإعلانات السياحية، جذب العملاء عبر الإنترنت.", skill_id=5, level=2, duration_hours=30, provider="Digital Tourism Hub", type="online", cost=120),
        Course(id=6, title="دورة المحاسبة وإدارة الإيرادات", description="إعداد الفواتير، متابعة الإيرادات والمصروفات، إعداد التقارير المالية.", skill_id=6, level=3, duration_hours=40, provider="معهد المحاسبة المعتمد", type="classroom", cost=250),
        Course(id=7, title="دورة اللغة الإنجليزية للسياحة", description="مصطلحات السفر والطيران، التواصل مع العملاء الأجانب، كتابة رسائل الحجز والتأكيد.", skill_id=7, level=2, duration_hours=45, provider="British Tourism Institute", type="online", cost=200),
        Course(id=8, title="دورة القيادة والإدارة", description="إدارة فرق العمل، التخطيط واتخاذ القرارات، إدارة الوقت والأزمات.", skill_id=8, level=4, duration_hours=35, provider="معهد القيادة الإدارية", type="workshop", cost=300),
    ]
    db.add_all(courses)
    db.flush()

    # ── Assessments ──
    a1 = Assessment(id=1, employee_id=4, assessor_id=4, type="self", assessment_date=date(2026, 9, 15), total_score=3.2, status="completed")
    db.add(a1)
    db.flush()
    db.add_all([
        AssessmentItem(assessment_id=1, skill_id=1, score=2, notes="بحاجة لتطوير مهارات حجز وإصدار التذاكر عبر Amadeus / Sabre"),
        AssessmentItem(assessment_id=1, skill_id=2, score=2, notes="أحتاج لتطوير مهارات معالجة الشكاوى والإقناع"),
        AssessmentItem(assessment_id=1, skill_id=3, score=4, notes="مستوى جيد في حجوزات الفنادق والبرامج السياحية"),
        AssessmentItem(assessment_id=1, skill_id=4, score=4, notes="أجيد استخدام Excel وWord وPowerPoint"),
        AssessmentItem(assessment_id=1, skill_id=5, score=3),
        AssessmentItem(assessment_id=1, skill_id=6, score=3),
    ])

    a2 = Assessment(id=2, employee_id=4, assessor_id=3, type="manager", assessment_date=date(2026, 9, 20), total_score=3.0, status="completed")
    db.add(a2)
    db.flush()
    db.add_all([
        AssessmentItem(assessment_id=2, skill_id=1, score=2, notes="تحتاج دورة متقدمة في أنظمة حجز الطيران"),
        AssessmentItem(assessment_id=2, skill_id=2, score=2, notes="يجب تطوير مهارات خدمة العملاء والتواصل"),
        AssessmentItem(assessment_id=2, skill_id=3, score=4, notes="ممتازة في حجوزات الفنادق والرحلات"),
        AssessmentItem(assessment_id=2, skill_id=4, score=4),
        AssessmentItem(assessment_id=2, skill_id=5, score=3),
        AssessmentItem(assessment_id=2, skill_id=6, score=3),
    ])
    db.flush()

    # ── Training Plans with Budget & Approvals ──
    tp1 = TrainingPlan(
        id=1, employee_id=4, start_date=date(2026, 10, 1), end_date=date(2026, 12, 31),
        status="pending_hr", is_approved=False, manager_approved=True,
        manager_notes="تمت مراجعة خطة أمل والموافقة عليها، يرجى اعتمادها من HR.",
        budget_estimated=450.0,
        ai_reason="سبب التوصية (AI): الموظفة تمتلك مهارات أنظمة حجز الطيران بمستوى 2/5 والمطلوب 5/5. فجوة حرجة بوزن 2.0."
    )
    db.add(tp1)
    db.flush()
    db.add_all([
        TrainingEnrollment(id=1, training_plan_id=1, course_id=1, enrolled_date=date(2026, 10, 1), status="in_progress", score=None),
        TrainingEnrollment(id=2, training_plan_id=1, course_id=2, enrolled_date=date(2026, 10, 15), status="enrolled"),
        TrainingEnrollment(id=3, training_plan_id=1, course_id=3, enrolled_date=date(2026, 11, 1), status="enrolled"),
    ])

    tp2 = TrainingPlan(
        id=2, employee_id=5, start_date=date(2026, 9, 1), end_date=date(2026, 12, 31),
        status="approved", is_approved=True, manager_approved=True,
        budget_estimated=270.0,
        ai_reason="سبب التوصية (AI): معالجة فجوة مهارات حجوزات الفنادق والتسويق الإلكتروني."
    )
    db.add(tp2)
    db.flush()
    db.add_all([
        TrainingEnrollment(id=4, training_plan_id=2, course_id=3, enrolled_date=date(2026, 9, 1), completed_date=date(2026, 9, 25), status="completed", score=92.0),
        TrainingEnrollment(id=5, training_plan_id=2, course_id=5, enrolled_date=date(2026, 10, 1), status="enrolled"),
    ])

    # ── Training Impact & Skill Upgrade Records ──
    db.add(TrainingImpact(
        id=1, employee_id=5, enrollment_id=4, skill_id=3,
        previous_level=2, new_level=3, gain=1.0, course_score=92.0,
        status="approved", approved_by=3, manager_notes="أظهرت سارة كفاءة عالية في حجوزات الفنادق وإعداد البرامج السياحية.",
        recorded_date=date(2026, 9, 26)
    ))

    # ── Notifications ──
    db.add_all([
        Notification(user_id=4, title="خطة تدريبية قيد الاعتماد", message="وافق مديرك المباشر على خطتك التدريبية في شركة الأفق، وهي بانتظار اعتماد الموارد البشرية.", link="/employee-plan.html"),
        Notification(user_id=3, title="طلب تسجيل دورة جديدة", message="سجلت الموظفة أمل حسن في دورة أنظمة حجز الطيران (Amadeus / Sabre).", link="/manager.html"),
        Notification(user_id=2, title="خطة تدريب جاهزة للاعتماد", message="خطة أمل حسن بانتظار الاعتماد النهائي من الموارد البشرية.", link="/hr-plans.html"),
    ])

    # ── AI Recommendations ──
    rec1 = AIRecommendation(
        employee_id=4, assessment_id=1,
        skill_gaps=[
            {"skill_name": "أنظمة حجز الطيران (Amadeus / Sabre)", "weight": 2.0, "current_level": 2, "target_level": 5, "gap": 3, "weighted_gap": 6.0, "priority": "critical"},
            {"skill_name": "اللغة الإنجليزية للسياحة", "weight": 1.8, "current_level": 1, "target_level": 4, "gap": 3, "weighted_gap": 5.4, "priority": "critical"},
            {"skill_name": "خدمة العملاء", "weight": 1.8, "current_level": 2, "target_level": 4, "gap": 2, "weighted_gap": 3.6, "priority": "high"},
            {"skill_name": "القيادة والإدارة", "weight": 1.6, "current_level": 2, "target_level": 4, "gap": 2, "weighted_gap": 3.2, "priority": "high"},
        ],
        recommended_courses=[
            {"course_id": 1, "course_title": "دورة أنظمة حجز الطيران (Amadeus / Sabre)", "skill_name": "أنظمة حجز الطيران (Amadeus / Sabre)", "priority": "critical", "predicted_gain": 1.8},
            {"course_id": 7, "course_title": "دورة اللغة الإنجليزية للسياحة", "skill_name": "اللغة الإنجليزية للسياحة", "priority": "critical", "predicted_gain": 1.5},
            {"course_id": 2, "course_title": "دورة خدمة العملاء", "skill_name": "خدمة العملاء", "priority": "high", "predicted_gain": 1.2},
        ],
        confidence_score=0.91,
        generated_at=datetime(2026, 9, 25, tzinfo=timezone.utc)
    )
    db.add(rec1)

    # ── Favorites & Reviews ──
    db.add_all([
        CourseFavorite(employee_id=4, course_id=1),
        CourseFavorite(employee_id=4, course_id=8),
        CourseFavorite(employee_id=5, course_id=5),
    ])
    db.add_all([
        CourseReview(employee_id=5, course_id=3, rating=4, comment="استفدت كثيراً في أنظمة حجز الفنادق وإعداد البرامج السياحية."),
        CourseReview(employee_id=6, course_id=1, rating=5, comment="دورة ممتازة في Amadeus وSabre، الشرح وافٍ والتطبيق عملي."),
        CourseReview(employee_id=7, course_id=5, rating=4, comment="محتوى مفيد جداً في التسويق السياحي عبر Facebook وInstagram."),
    ])

    db.commit()
    db.close()
    print("✅ تم إدخال بيانات شركة الأفق للسفر والسياحة بنجاح!")


if __name__ == "__main__":
    seed()
