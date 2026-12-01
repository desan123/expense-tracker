import datetime as dt

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Budget, Category, Expense, User
from ..schemas import (
    MONTH_PATTERN,
    CategoryTotal,
    DailySummary,
    DayTotal,
    MonthlySummary,
)

router = APIRouter(prefix="/summary", tags=["summary"])


def month_range(month: str) -> tuple[dt.date, dt.date]:
    """Return (first day of month, first day of next month)."""
    year, mon = int(month[:4]), int(month[5:7])
    start = dt.date(year, mon, 1)
    end = dt.date(year + 1, 1, 1) if mon == 12 else dt.date(year, mon + 1, 1)
    return start, end


@router.get("/daily", response_model=DailySummary)
def daily_summary(
    date: dt.date = Query(..., description="YYYY-MM-DD"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    total, count = db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0), func.count(Expense.id)).where(
            Expense.user_id == user.id, Expense.expense_date == date
        )
    ).one()
    return DailySummary(date=date, total=total, count=count)


@router.get("/monthly", response_model=MonthlySummary)
def monthly_summary(
    month: str = Query(..., pattern=MONTH_PATTERN, description="YYYY-MM"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    start, end = month_range(month)
    in_month = (
        Expense.user_id == user.id,
        Expense.expense_date >= start,
        Expense.expense_date < end,
    )

    total, count = db.execute(
        select(func.coalesce(func.sum(Expense.amount), 0), func.count(Expense.id)).where(*in_month)
    ).one()

    by_category = db.execute(
        select(Expense.category_id, Category.name, func.sum(Expense.amount))
        .outerjoin(Category, Category.id == Expense.category_id)
        .where(*in_month)
        .group_by(Expense.category_id, Category.name)
        .order_by(func.sum(Expense.amount).desc())
    ).all()

    by_day = db.execute(
        select(Expense.expense_date, func.sum(Expense.amount))
        .where(*in_month)
        .group_by(Expense.expense_date)
        .order_by(Expense.expense_date)
    ).all()

    budget = db.scalar(select(Budget.amount).where(Budget.user_id == user.id, Budget.month == month))

    return MonthlySummary(
        month=month,
        total=total,
        count=count,
        budget=budget,
        remaining=None if budget is None else budget - total,
        by_category=[
            CategoryTotal(category_id=cid, category=name or "Uncategorized", total=amount)
            for cid, name, amount in by_category
        ],
        by_day=[DayTotal(date=d, total=amount) for d, amount in by_day],
    )
