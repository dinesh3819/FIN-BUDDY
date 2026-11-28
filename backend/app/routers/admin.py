from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import MentorAssignment, NGOProfile, User
from ..schemas import CertificationId, Language, OrgName, Password, PersonName, Username
from ..security import hash_password, require_role

router = APIRouter(prefix="/api/admin", tags=["admin"])

admin_only = require_role("SUPER_ADMIN")


class NGOCreateIn(BaseModel):
    email: EmailStr
    username: Username
    password: Password
    name: PersonName
    ngo_name: OrgName
    certification_id: CertificationId
    languages: list[Language] = Field(default_factory=lambda: ["en"], min_length=1, max_length=6)


@router.post("/ngo", status_code=201)
def provision_ngo(body: NGOCreateIn, admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    """NGO accounts exist ONLY via admin provisioning: no public signup path."""
    if db.query(User).filter((User.email == body.email) | (User.username == body.username)).first():
        raise HTTPException(409, "Email or username already exists")
    if db.query(NGOProfile).filter(NGOProfile.certification_id == body.certification_id).first():
        raise HTTPException(409, "Certification ID already registered")
    mentor = User(email=body.email, username=body.username,
                  password_hash=hash_password(body.password),
                  name=body.name, role="NGO_MENTOR", age=18)
    db.add(mentor)
    db.flush()
    db.add(NGOProfile(mentor_id=mentor.id, ngo_name=body.ngo_name,
                      certification_id=body.certification_id, languages=body.languages))
    db.commit()
    return {"mentor_id": mentor.id, "username": mentor.username, "ngo_name": body.ngo_name}


@router.get("/ngo")
def list_ngos(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    rows = db.query(NGOProfile).all()
    out = []
    for p in rows:
        u = db.get(User, p.mentor_id)
        active_cases = (db.query(MentorAssignment)
                        .filter(MentorAssignment.mentor_id == p.mentor_id,
                                MentorAssignment.status == "active").count())
        out.append({"mentor_id": p.mentor_id, "name": u.name if u else "?",
                    "ngo_name": p.ngo_name, "certification_id": p.certification_id,
                    "languages": p.languages, "is_active": p.is_active,
                    "active_cases": active_cases})
    return {"ngos": out}


@router.get("/users")
def list_users(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    rows = db.query(User).filter(User.role == "USER").order_by(User.created_at.desc()).limit(200).all()
    return {"users": [{"id": u.id, "name": u.name, "username": u.username,
                       "tier": u.literacy_tier, "language": u.language,
                       "joined": u.created_at.isoformat()} for u in rows]}


@router.get("/stats")
def stats(admin: User = Depends(admin_only), db: Session = Depends(get_db)):
    return {
        "total_users": db.query(User).filter(User.role == "USER").count(),
        "total_mentors": db.query(User).filter(User.role == "NGO_MENTOR").count(),
        "open_cases": db.query(MentorAssignment).filter(MentorAssignment.status == "open").count(),
        "active_cases": db.query(MentorAssignment).filter(MentorAssignment.status == "active").count(),
        "resolved_cases": db.query(MentorAssignment).filter(MentorAssignment.status == "resolved").count(),
    }
