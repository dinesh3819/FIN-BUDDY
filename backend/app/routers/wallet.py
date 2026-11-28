from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User, WalletTransaction
from ..security import get_current_user
from ..services import ensure_wallet

router = APIRouter(prefix="/api/wallet", tags=["wallet"])


@router.get("")
def get_wallet(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    w = ensure_wallet(db, user.id)
    db.commit()
    level = 1 + w.xp // 100
    return {"coins": w.coins, "xp": w.xp, "level": level,
            "xp_to_next_level": 100 - (w.xp % 100)}


@router.get("/transactions")
def transactions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (db.query(WalletTransaction).filter(WalletTransaction.user_id == user.id)
            .order_by(WalletTransaction.created_at.desc()).limit(50).all())
    return {"transactions": [{"coins": t.coins_delta, "xp": t.xp_delta, "reason": t.reason,
                              "at": t.created_at.isoformat()} for t in rows]}
