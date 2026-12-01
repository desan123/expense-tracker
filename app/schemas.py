from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field

MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class ExpenseIn(BaseModel):
    amount: int = Field(gt=0, description="Smallest currency unit, e.g. cents or paise")
    description: str = Field(default="", max_length=255)
    expense_date: date
    category_id: int | None = None


class ExpenseOut(ExpenseIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class BudgetIn(BaseModel):
    amount: int = Field(gt=0)


class CategoryTotal(BaseModel):
    category_id: int | None
    category: str
    total: int


class DayTotal(BaseModel):
    date: date
    total: int


class DailySummary(BaseModel):
    date: date
    total: int
    count: int


class MonthlySummary(BaseModel):
    month: str
    total: int
    count: int
    budget: int | None
    remaining: int | None
    by_category: list[CategoryTotal]
    by_day: list[DayTotal]
