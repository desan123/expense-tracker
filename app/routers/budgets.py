from fastapi import APIRouter, Depends, Path
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Budget, User
from ..schemas import MONTH_PATTERN, BudgetIn

router = APIRouter(prefix="/budgets", tags=["budgets"])


@router.put("/{month}", response_model=BudgetIn)
def set_budget(
    body: BudgetIn,
    month: str = Path(pattern=MONTH_PATTERN, description="YYYY-MM"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    budget = db.scalar(select(Budget).where(Budget.user_id == user.id, Budget.month == month))
    if budget is None:
        budget = Budget(user_id=user.id, month=month, amount=body.amount)
        db.add(budget)
    else:
        budget.amount = body.amount
    db.commit()
    return BudgetIn(amount=budget.amount)
