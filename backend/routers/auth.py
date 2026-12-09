"""Authentication routes — login, logout, me, and user accounts."""
from uuid import uuid4
import secrets
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from config import ACCESS_TOKEN_EXPIRE_MINUTES, COOKIE_SAMESITE, COOKIE_SECURE, LOGIN_MAX_ATTEMPTS
from models import Employee, PasswordResetRequest, User, UserChangeRequest, get_db
from schemas import (
    LoginRequest, PasswordChangeRequest, PasswordResetRequestCreate,
    PasswordResetRequestDecision, TokenResponse, UserChangeRequestCreate,
    UserChangeRequestDecision, UserOut
)
from auth import (
    create_token, get_current_user, require_role,
    revoke_token, hash_password, verify_password
)
from services.audit_service import log_action

router = APIRouter(tags=["Auth"])

LOGIN_ATTEMPTS = defaultdict(deque)
LOGIN_ATTEMPTS_LOCK = Lock()
LOGIN_WINDOW = timedelta(minutes=15)
RESET_REQUEST_ATTEMPTS = defaultdict(deque)


def enforce_login_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = datetime.now(timezone.utc)
    with LOGIN_ATTEMPTS_LOCK:
        attempts = LOGIN_ATTEMPTS[client_ip]
        while attempts and now - attempts[0] > LOGIN_WINDOW:
            attempts.popleft()
        if len(attempts) >= LOGIN_MAX_ATTEMPTS:
            raise HTTPException(status_code=429, detail="تم تجاوز عدد محاولات تسجيل الدخول، حاول لاحقًا")


def record_failed_login(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    with LOGIN_ATTEMPTS_LOCK:
        LOGIN_ATTEMPTS[client_ip].append(datetime.now(timezone.utc))


def clear_login_attempts(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    with LOGIN_ATTEMPTS_LOCK:
        LOGIN_ATTEMPTS.pop(client_ip, None)


def enforce_password_reset_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = datetime.now(timezone.utc)
    with LOGIN_ATTEMPTS_LOCK:
        attempts = RESET_REQUEST_ATTEMPTS[client_ip]
        while attempts and now - attempts[0] > LOGIN_WINDOW:
            attempts.popleft()
        if len(attempts) >= 5:
            raise HTTPException(status_code=429, detail="تم تجاوز عدد طلبات الاستعادة، حاول لاحقاً")
        attempts.append(now)


@router.post("/api/auth/login", response_model=TokenResponse)
def login(req: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)):
    enforce_login_rate_limit(request)
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        record_failed_login(request)
        raise HTTPException(status_code=401, detail="بيانات الدخول غير صحيحة")
    if not user.is_active:
        record_failed_login(request)
        raise HTTPException(status_code=403, detail="الحساب معطل")

    clear_login_attempts(request)

    token = create_token(user.id, user.role)
    csrf_token = uuid4().hex
    max_age = ACCESS_TOKEN_EXPIRE_MINUTES * 60
    response.set_cookie(
        key="access_token",
        value=token,
        max_age=max_age,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        max_age=max_age,
        httponly=False,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path="/",
    )
    log_action(db, user, "login", "auth", user.id, "تسجيل دخول ناجح")
    db.commit()
    return {"user": UserOut.model_validate(user)}


@router.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.put("/api/auth/change-password")
def change_password(
    req: PasswordChangeRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_password(req.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="كلمة المرور الحالية غير صحيحة")
    if verify_password(req.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="اختر كلمة مرور مختلفة عن الحالية")

    user.password_hash = hash_password(req.new_password)
    user.password_changed_at = datetime.now(timezone.utc)
    token = request.cookies.get("access_token")
    if token:
        revoke_token(token, db)
    log_action(db, user, "change_password", "user", user.id, "تغيير كلمة المرور")
    db.commit()
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("csrf_token", path="/")
    return {"message": "تم تغيير كلمة المرور. سجّل الدخول مجدداً."}


@router.post("/api/auth/password-reset-requests", status_code=status.HTTP_202_ACCEPTED)
def create_password_reset_request(
    req: PasswordResetRequestCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    enforce_password_reset_rate_limit(request)
    account = db.query(User).filter(User.email == req.email).first()
    if account and account.is_active:
        pending = db.query(PasswordResetRequest).filter(
            PasswordResetRequest.user_id == account.id,
            PasswordResetRequest.status == "pending",
        ).first()
        if not pending:
            db.add(PasswordResetRequest(user_id=account.id, status="pending"))
            db.commit()
    return {
        "message": "إذا كان البريد مرتبطاً بحساب نشط، فسيصل طلب الاستعادة إلى مدير النظام للمراجعة."
    }


@router.post("/api/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get("access_token")
    if token:
        revoke_token(token, db)
        db.commit()
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("csrf_token", path="/")


@router.get("/api/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    return [UserOut.model_validate(u) for u in db.query(User).all()]


def password_reset_payload(reset_request: PasswordResetRequest) -> dict:
    return {
        "id": reset_request.id,
        "user_id": reset_request.user_id,
        "user_name": reset_request.user.name if reset_request.user else "—",
        "user_email": reset_request.user.email if reset_request.user else "—",
        "user_role": reset_request.user.role if reset_request.user else "—",
        "status": reset_request.status,
        "review_notes": reset_request.review_notes,
        "reviewer_name": reset_request.reviewer.name if reset_request.reviewer else None,
        "created_at": reset_request.created_at.isoformat() if reset_request.created_at else None,
        "reviewed_at": reset_request.reviewed_at.isoformat() if reset_request.reviewed_at else None,
    }


@router.get("/api/users/password-reset-requests")
def list_password_reset_requests(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    requests = db.query(PasswordResetRequest).order_by(
        PasswordResetRequest.created_at.desc(),
        PasswordResetRequest.id.desc(),
    ).all()
    return [password_reset_payload(item) for item in requests]


@router.put("/api/users/password-reset-requests/{request_id}/decision")
def decide_password_reset_request(
    request_id: int,
    req: PasswordResetRequestDecision,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    reset_request = db.query(PasswordResetRequest).filter(
        PasswordResetRequest.id == request_id
    ).first()
    if not reset_request:
        raise HTTPException(status_code=404, detail="طلب استعادة كلمة المرور غير موجود")
    if reset_request.status != "pending":
        raise HTTPException(status_code=409, detail="تمت مراجعة هذا الطلب مسبقاً")
    if not reset_request.user or not reset_request.user.is_active:
        raise HTTPException(status_code=409, detail="الحساب غير موجود أو معطّل")

    temporary_password = None
    if req.approved:
        temporary_password = secrets.token_urlsafe(15)
        reset_request.user.password_hash = hash_password(temporary_password)
        reset_request.user.password_changed_at = datetime.now(timezone.utc)
        reset_request.status = "approved"
    else:
        if not req.notes or not req.notes.strip():
            raise HTTPException(status_code=400, detail="اكتب سبب رفض الطلب")
        reset_request.status = "rejected"

    reset_request.reviewer_id = user.id
    reset_request.review_notes = req.notes.strip() if req.notes else None
    reset_request.reviewed_at = datetime.now(timezone.utc)
    log_action(
        db,
        user,
        "review_password_reset_request",
        "password_reset_request",
        reset_request.id,
        f"{'الموافقة على' if req.approved else 'رفض'} طلب استعادة كلمة المرور للحساب {reset_request.user.email}",
    )
    db.commit()
    db.refresh(reset_request)
    payload = password_reset_payload(reset_request)
    if temporary_password:
        payload["temporary_password"] = temporary_password
    return payload


def change_request_payload(change_request: UserChangeRequest) -> dict:
    return {
        "id": change_request.id,
        "user_id": change_request.user_id,
        "user_name": change_request.user.name if change_request.user else "—",
        "user_email": change_request.user.email if change_request.user else "—",
        "requested_changes": change_request.requested_changes,
        "status": change_request.status,
        "review_notes": change_request.review_notes,
        "reviewer_name": change_request.reviewer.name if change_request.reviewer else None,
        "created_at": change_request.created_at.isoformat() if change_request.created_at else None,
        "reviewed_at": change_request.reviewed_at.isoformat() if change_request.reviewed_at else None,
    }


@router.post("/api/users/me/change-requests")
def create_user_change_request(
    req: UserChangeRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role == "admin":
        raise HTTPException(status_code=403, detail="مدير النظام لا يرسل طلب تعديل بياناته")
    changes = req.model_dump(exclude_unset=True)
    for key, value in changes.items():
        if isinstance(value, str):
            value = value.strip()
            changes[key] = value or None
    changes = {key: value for key, value in changes.items() if value is not None}
    if not changes:
        raise HTTPException(status_code=400, detail="أدخل تغييراً واحداً على الأقل")
    if "email" in changes:
        changes["email"] = changes["email"].lower()
        if db.query(User).filter(User.email == changes["email"], User.id != user.id).first():
            raise HTTPException(status_code=409, detail="البريد الإلكتروني مستخدم مسبقاً")

    request_record = UserChangeRequest(
        user_id=user.id,
        requested_changes=changes,
        status="pending",
    )
    db.add(request_record)
    db.commit()
    db.refresh(request_record)
    return change_request_payload(request_record)


@router.get("/api/users/me/change-requests")
def list_my_user_change_requests(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role == "admin":
        raise HTTPException(status_code=403, detail="مدير النظام لا يرسل طلبات تعديل لحسابه")
    requests = (
        db.query(UserChangeRequest)
        .filter(UserChangeRequest.user_id == user.id)
        .order_by(UserChangeRequest.created_at.desc(), UserChangeRequest.id.desc())
        .all()
    )
    return [change_request_payload(item) for item in requests]


@router.get("/api/users/change-requests")
def list_user_change_requests(
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    requests = (
        db.query(UserChangeRequest)
        .order_by(UserChangeRequest.created_at.desc(), UserChangeRequest.id.desc())
        .all()
    )
    return [change_request_payload(item) for item in requests]


@router.put("/api/users/change-requests/{request_id}/decision")
def decide_user_change_request(
    request_id: int,
    req: UserChangeRequestDecision,
    db: Session = Depends(get_db),
    user: User = Depends(require_role("admin")),
):
    request_record = db.query(UserChangeRequest).filter(UserChangeRequest.id == request_id).first()
    if not request_record:
        raise HTTPException(status_code=404, detail="طلب التعديل غير موجود")
    if request_record.status != "pending":
        raise HTTPException(status_code=409, detail="تمت مراجعة هذا الطلب مسبقاً")

    changes = request_record.requested_changes or {}
    target_user = request_record.user
    if not target_user:
        raise HTTPException(status_code=404, detail="المستخدم المرتبط بالطلب غير موجود")
    employee = db.query(Employee).filter(Employee.user_id == target_user.id).first()

    if req.approved:
        if not employee and {"position", "phone"} & changes.keys():
            raise HTTPException(status_code=422, detail="لا يوجد ملف وظيفي لتحديث المسمى أو الهاتف")
        if "email" in changes and db.query(User).filter(
            User.email == changes["email"], User.id != target_user.id
        ).first():
            raise HTTPException(status_code=409, detail="البريد المطلوب مستخدم من حساب آخر")
        if "name" in changes:
            target_user.name = changes["name"]
        if "email" in changes:
            target_user.email = changes["email"]
        if employee:
            if "position" in changes:
                employee.position = changes["position"]
            if "phone" in changes:
                employee.phone = changes["phone"]
        request_record.status = "approved"
    else:
        if not req.notes or not req.notes.strip():
            raise HTTPException(status_code=400, detail="اكتب سبب رفض الطلب")
        request_record.status = "rejected"

    request_record.reviewer_id = user.id
    request_record.review_notes = req.notes.strip() if req.notes else None
    request_record.reviewed_at = datetime.now(timezone.utc)
    log_action(
        db,
        user,
        "review_user_change_request",
        "user_change_request",
        request_record.id,
        f"{'اعتماد' if req.approved else 'رفض'} طلب تعديل بيانات {target_user.name}",
    )
    db.commit()
    db.refresh(request_record)
    return change_request_payload(request_record)
