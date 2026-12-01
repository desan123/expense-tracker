from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Category, Expense, User
from ..schemas import MONTH_PATTERN, ExpenseIn, ExpenseOut
from .summary import month_range

router = APIRouter(prefix="/expenses", tags=["expenses"])


def _check_category(db: Session, user: User, category_id: int | None):
    if category_id is None:
        return
    owned = db.scalar(
        select(Category.id).where(Category.id == category_id, Category.user_id == user.id)
    )
    if owned is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown category_id")


def _get_owned(db: Session, user: User, expense_id: int) -> Expense:
    expense = db.scalar(select(Expense).where(Expense.id == expense_id, Expense.user_id == user.id))
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    return expense


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    body: ExpenseIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    _check_category(db, user, body.category_id)
    expense = Expense(user_id=user.id, **body.model_dump())
    db.add(expense)
    db.commit()
    return expense


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    date: date | None = Query(None, description="Filter by one day (YYYY-MM-DD)"),
    month: str | None = Query(None, pattern=MONTH_PATTERN, description="Filter by month (YYYY-MM)"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if date and month:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Use either date or month, not both")
    query = select(Expense).where(Expense.user_id == user.id)
    if date:
        query = query.where(Expense.expense_date == date)
    elif month:
        start, end = month_range(month)
        query = query.where(Expense.expense_date >= start, Expense.expense_date < end)
    query = query.order_by(Expense.expense_date.desc(), Expense.id.desc())
    return db.scalars(query).all()


@router.get("/{expense_id}", response_model=ExpenseOut)
def get_expense(
    expense_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    return _get_owned(db, user, expense_id)


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    body: ExpenseIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    expense = _get_owned(db, user, expense_id)
    _check_category(db, user, body.category_id)
    for key, value in body.model_dump().items():
        setattr(expense, key, value)
    db.commit()
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
):
    db.delete(_get_owned(db, user, expense_id))
    db.commit()
