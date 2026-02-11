from datetime import datetime

from pydantic import BaseModel, Field

from app.models import DepartmentType, EmployeeRole, ItemType


class DepartmentCreate(BaseModel):
    name: str
    type: DepartmentType


class DepartmentRead(DepartmentCreate):
    id: int

    class Config:
        from_attributes = True


class EmployeeCreate(BaseModel):
    full_name: str
    role: EmployeeRole
    department_id: int


class EmployeeUpdate(BaseModel):
    full_name: str | None = None
    role: EmployeeRole | None = None
    department_id: int | None = None
    is_active: bool | None = None


class EmployeeRead(BaseModel):
    id: int
    full_name: str
    role: EmployeeRole
    department_id: int
    is_active: bool

    class Config:
        from_attributes = True


class ItemCreate(BaseModel):
    name: str
    department_id: int
    item_type: ItemType
    price: float = Field(gt=0)


class ItemUpdate(BaseModel):
    name: str | None = None
    item_type: ItemType | None = None
    price: float | None = Field(default=None, gt=0)
    is_active: bool | None = None


class ItemRead(BaseModel):
    id: int
    name: str
    department_id: int
    item_type: ItemType
    price: float
    is_active: bool

    class Config:
        from_attributes = True


class ReceiptLineCreate(BaseModel):
    item_id: int
    quantity: float = Field(gt=0)


class ReceiptCreate(BaseModel):
    employee_id: int
    department_id: int
    lines: list[ReceiptLineCreate]
    fiscalize: bool = False


class ReceiptLineRead(BaseModel):
    item_id: int
    quantity: float
    unit_price: float
    line_total: float

    class Config:
        from_attributes = True


class ReceiptRead(BaseModel):
    id: int
    employee_id: int
    department_id: int
    total_amount: float
    fiscalized: bool
    fiscal_receipt_id: str | None
    created_at: datetime
    lines: list[ReceiptLineRead]

    class Config:
        from_attributes = True


class DepartmentSummary(BaseModel):
    department_id: int
    department_name: str
    total_sales: float
    receipts_count: int


class EmployeeSummary(BaseModel):
    employee_id: int
    employee_name: str
    total_sales: float
    receipts_count: int
