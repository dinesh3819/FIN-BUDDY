import random

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..content import STOCK_SYMBOLS
from ..database import get_db
from ..models import MarketState, StockHolding, StockOrder, User
from ..security import get_current_user
from ..services import adjust_wallet, ensure_wallet, log_event

router = APIRouter(prefix="/api/sim/stocks", tags=["stock-simulator"])

CRASH_PROBABILITY = 0.04   # per tick, when market is normal
CRASH_DURATION = 6         # ticks
RECOVERY_DURATION = 8


class OrderIn(BaseModel):
    symbol: str = Field(max_length=12)
    side: str = Field(max_length=4)      # buy | sell
    quantity: int = Field(le=10_000)     # positivity is checked with a friendlier message below


def _gate(user: User):
    if user.literacy_tier not in ("advanced", "expert"):
        raise HTTPException(403, "Stock simulator unlocks at the Advanced tier. Keep learning to get there!")


def _get_market(db: Session) -> MarketState:
    m = db.get(MarketState, 1)
    if m is None:
        m = MarketState(id=1, tick=0, phase="normal", phase_ticks_left=0,
                        prices={s: v["base"] for s, v in STOCK_SYMBOLS.items()})
        db.add(m)
        db.flush()
    return m


def _advance_market(db: Session) -> MarketState:
    """One tick per market fetch: random-walk prices; the black-swan agent
    occasionally triggers a controlled crash, then a recovery phase."""
    m = _get_market(db)
    m.tick += 1
    prices = dict(m.prices)

    if m.phase == "normal" and random.random() < CRASH_PROBABILITY:
        m.phase = "crash"
        m.phase_ticks_left = CRASH_DURATION
    elif m.phase_ticks_left <= 0:
        if m.phase == "crash":
            m.phase = "recovery"
            m.phase_ticks_left = RECOVERY_DURATION
        elif m.phase == "recovery":
            m.phase = "normal"

    drift = {"normal": (-0.015, 0.017), "crash": (-0.09, -0.02), "recovery": (0.005, 0.05)}[m.phase]
    for sym in prices:
        change = random.uniform(*drift)
        prices[sym] = round(max(1.0, prices[sym] * (1 + change)), 2)
    m.prices = prices
    if m.phase != "normal":
        m.phase_ticks_left -= 1
    return m


@router.get("/market")
def market(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _gate(user)
    m = _advance_market(db)
    db.commit()
    return {"tick": m.tick, "phase": m.phase,
            "stocks": [{"symbol": s, "name": STOCK_SYMBOLS[s]["name"], "price": m.prices[s],
                        "base": STOCK_SYMBOLS[s]["base"]} for s in STOCK_SYMBOLS]}


@router.post("/order")
def order(body: OrderIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _gate(user)
    if body.symbol not in STOCK_SYMBOLS:
        raise HTTPException(404, "Unknown symbol")
    if body.side not in ("buy", "sell"):
        raise HTTPException(400, "side must be buy | sell")
    if body.quantity <= 0:
        raise HTTPException(400, "quantity must be positive")

    m = _get_market(db)
    price = m.prices[body.symbol]
    cost = round(price * body.quantity, 2)
    wallet = ensure_wallet(db, user.id)
    holding = (db.query(StockHolding)
               .filter(StockHolding.user_id == user.id, StockHolding.symbol == body.symbol)
               .first())

    if body.side == "buy":
        if wallet.coins < cost:
            raise HTTPException(400, f"Insufficient coins: need {cost}, have {wallet.coins}")
        adjust_wallet(db, user.id, coins=-int(cost), reason=f"Buy {body.quantity} {body.symbol} @ {price}")
        if holding is None:
            holding = StockHolding(user_id=user.id, symbol=body.symbol, quantity=0, avg_price=0)
            db.add(holding)
        total_qty = holding.quantity + body.quantity
        holding.avg_price = round((holding.avg_price * holding.quantity + cost) / total_qty, 2)
        holding.quantity = total_qty
    else:
        if holding is None or holding.quantity < body.quantity:
            raise HTTPException(400, "Not enough shares to sell")
        adjust_wallet(db, user.id, coins=int(cost), reason=f"Sell {body.quantity} {body.symbol} @ {price}")
        holding.quantity -= body.quantity

    db.add(StockOrder(user_id=user.id, symbol=body.symbol, side=body.side,
                      quantity=body.quantity, price=price, market_phase=m.phase))
    # Behavioral signal: selling during a crash = possible panic; the Behavior
    # Agent reads these events to curate remedial lessons.
    behavior = "panic_sell" if (body.side == "sell" and m.phase == "crash") else \
               "dip_buy" if (body.side == "buy" and m.phase == "crash") else "normal_trade"
    log_event(db, user.id, "stock_order",
              {"symbol": body.symbol, "side": body.side, "qty": body.quantity,
               "price": price, "phase": m.phase, "behavior": behavior})
    db.commit()
    return {"filled": True, "symbol": body.symbol, "side": body.side,
            "quantity": body.quantity, "price": price, "cost": cost,
            "market_phase": m.phase, "behavior_flag": behavior}


@router.get("/portfolio")
def portfolio(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _gate(user)
    m = _get_market(db)
    holdings = (db.query(StockHolding)
                .filter(StockHolding.user_id == user.id, StockHolding.quantity > 0).all())
    wallet = ensure_wallet(db, user.id)
    out, total_value = [], 0.0
    for h in holdings:
        cur = m.prices.get(h.symbol, 0)
        value = round(cur * h.quantity, 2)
        total_value += value
        out.append({"symbol": h.symbol, "quantity": h.quantity, "avg_price": h.avg_price,
                    "current_price": cur, "value": value,
                    "pnl_pct": round(100 * (cur - h.avg_price) / h.avg_price, 2) if h.avg_price else 0})
    orders = (db.query(StockOrder).filter(StockOrder.user_id == user.id)
              .order_by(StockOrder.created_at.desc()).limit(20).all())
    panic_sells = sum(1 for o in orders if o.side == "sell" and o.market_phase == "crash")
    db.commit()
    return {"cash_coins": wallet.coins, "holdings": out, "holdings_value": round(total_value, 2),
            "recent_orders": [{"symbol": o.symbol, "side": o.side, "qty": o.quantity,
                               "price": o.price, "phase": o.market_phase} for o in orders],
            "behavior_insight": ("You sold during a crash recently: revisit the 'How the Stock Market Works' "
                                 "lesson on panic selling.") if panic_sells else
                                "Trading discipline looks steady. Keep positions diversified."}
