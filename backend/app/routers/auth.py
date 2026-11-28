from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ConsentRecord, FinancialProfile, User
from ..schemas import Age, Gender, Language, Password, PersonName, Username
from ..security import create_token, get_current_user, hash_password, verify_password
from ..services import ensure_wallet, log_event

router = APIRouter(prefix="/api/auth", tags=["auth"])

SUPPORTED_LANGUAGES = ["en", "hi", "mr", "ta", "te", "bn"]
_DUMMY_HASH = hash_password("timing-equaliser-not-a-real-password")


class SignupIn(BaseModel):
    email: EmailStr
    username: Username
    password: Password
    name: PersonName
    gender: Gender = ""
    age: Age  # 18+ only (DPDP guardian-consent avoidance)
    language: Language = "en"
    ngo_consent: bool = False

    @field_validator("email")
    @classmethod
    def _lower_email(cls, v: str) -> str:
        return v.strip().lower()


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=255)  # username or email
    password: str = Field(min_length=1, max_length=128)


def user_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "username": u.username, "name": u.name,
            "gender": u.gender, "age": u.age, "language": u.language,
            "role": u.role, "literacy_tier": u.literacy_tier}


@router.get("/languages")
def languages():
    return {"languages": SUPPORTED_LANGUAGES}


@router.post("/signup", status_code=201)
def signup(body: SignupIn, db: Session = Depends(get_db)):
    if body.language not in SUPPORTED_LANGUAGES:
        raise HTTPException(400, "Unsupported language")
    if db.query(User).filter((User.email == body.email) | (User.username == body.username)).first():
        raise HTTPException(409, "Email or username already registered")
    user = User(email=body.email, username=body.username,
                password_hash=hash_password(body.password),
                name=body.name, gender=body.gender, age=body.age, language=body.language)
    db.add(user)
    db.flush()
    db.add(FinancialProfile(user_id=user.id))
    db.add(ConsentRecord(user_id=user.id, consent_type="ngo_share", granted=body.ngo_consent))
    ensure_wallet(db, user.id)
    log_event(db, user.id, "signup", {"language": body.language})
    db.commit()
    return {"token": create_token(user.id, user.role), "user": user_out(user)}


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    ident = body.username.strip()
    user = db.query(User).filter((User.username == ident) | (User.email == ident.lower())).first()
    # Always run one bcrypt check so an unknown username takes as long as a wrong
    # password: response time must not reveal which accounts exist.
    password_ok = verify_password(body.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        raise HTTPException(401, "Invalid credentials")
    return {"token": create_token(user.id, user.role), "user": user_out(user)}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"user": user_out(user)}
