from datetime import datetime

from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.fiscal import FiscalService
from app.models import Department, Employee, EmployeeRole, Item, Receipt, ReceiptLine
from app.schemas import (
    DepartmentCreate,
    DepartmentRead,
    DepartmentSummary,
    EmployeeCreate,
    EmployeeRead,
    EmployeeSummary,
    EmployeeUpdate,
    ItemCreate,
    ItemRead,
    ItemUpdate,
    ReceiptCreate,
    ReceiptRead,
)

app = FastAPI(title="Hostel & Cafe Accounting Platform", version="0.1.0")
Base.metadata.create_all(bind=engine)


def require_owner(x_role: str = Header(default="worker")):
    if x_role != "owner":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Owner permissions required")


def seed_departments(db: Session):
    if db.query(Department).count() == 0:
        db.add_all(
            [
                Department(name="Hostel", type="hostel"),
                Department(name="Cafe", type="cafe"),
            ]
        )
        db.commit()


@app.on_event("startup")
def startup_seed():
    db = next(get_db())
    seed_departments(db)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/departments", response_model=DepartmentRead, dependencies=[Depends(require_owner)])
def create_department(payload: DepartmentCreate, db: Session = Depends(get_db)):
    dep = Department(**payload.model_dump())
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return dep


@app.get("/departments", response_model=list[DepartmentRead])
def list_departments(db: Session = Depends(get_db)):
    seed_departments(db)
    return db.query(Department).all()


@app.post("/employees", response_model=EmployeeRead, dependencies=[Depends(require_owner)])
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    department = db.get(Department, payload.department_id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    employee = Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@app.get("/employees", response_model=list[EmployeeRead], dependencies=[Depends(require_owner)])
def list_employees(db: Session = Depends(get_db)):
    return db.query(Employee).all()


@app.put("/employees/{employee_id}", response_model=EmployeeRead, dependencies=[Depends(require_owner)])
def update_employee(employee_id: int, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    employee = db.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(employee, key, value)

    db.commit()
    db.refresh(employee)
    return employee


@app.post("/items", response_model=ItemRead, dependencies=[Depends(require_owner)])
def create_item(payload: ItemCreate, db: Session = Depends(get_db)):
    department = db.get(Department, payload.department_id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")

    item = Item(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.get("/items", response_model=list[ItemRead])
def list_items(department_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Item)
    if department_id is not None:
        query = query.filter(Item.department_id == department_id)
    return query.all()


@app.put("/items/{item_id}", response_model=ItemRead, dependencies=[Depends(require_owner)])
def update_item(item_id: int, payload: ItemUpdate, db: Session = Depends(get_db)):
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return item


@app.post("/receipts", response_model=ReceiptRead)
def create_receipt(payload: ReceiptCreate, db: Session = Depends(get_db), x_employee_id: int | None = Header(default=None)):
    employee = db.get(Employee, payload.employee_id)
    if not employee or not employee.is_active:
        raise HTTPException(status_code=404, detail="Employee not found or inactive")

    if x_employee_id is not None and x_employee_id != payload.employee_id and employee.role != EmployeeRole.owner:
        raise HTTPException(status_code=403, detail="Cannot create receipts for another employee")

    if employee.department_id != payload.department_id and employee.role != EmployeeRole.owner:
        raise HTTPException(status_code=403, detail="Employee department mismatch")

    line_objects: list[ReceiptLine] = []
    total = 0.0

    for line in payload.lines:
        item = db.get(Item, line.item_id)
        if not item or not item.is_active:
            raise HTTPException(status_code=404, detail=f"Item {line.item_id} not found or inactive")
        if item.department_id != payload.department_id:
            raise HTTPException(status_code=400, detail="Item belongs to another department")

        line_total = item.price * line.quantity
        total += line_total
        line_objects.append(
            ReceiptLine(item_id=item.id, quantity=line.quantity, unit_price=item.price, line_total=line_total)
        )

    receipt = Receipt(
        employee_id=payload.employee_id,
        department_id=payload.department_id,
        total_amount=round(total, 2),
        lines=line_objects,
    )

    db.add(receipt)
    db.commit()
    db.refresh(receipt)

    if payload.fiscalize:
        fiscal_id = FiscalService.fiscalize(receipt.id, receipt.total_amount)
        receipt.fiscalized = True
        receipt.fiscal_receipt_id = fiscal_id
        db.commit()
        db.refresh(receipt)

    return receipt


@app.get("/reports/department-summary", response_model=list[DepartmentSummary], dependencies=[Depends(require_owner)])
def department_summary(
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(
            Department.id.label("department_id"),
            Department.name.label("department_name"),
            func.coalesce(func.sum(Receipt.total_amount), 0.0).label("total_sales"),
            func.count(Receipt.id).label("receipts_count"),
        )
        .outerjoin(Receipt, Receipt.department_id == Department.id)
        .group_by(Department.id, Department.name)
    )

    if date_from:
        query = query.filter(Receipt.created_at >= date_from)
    if date_to:
        query = query.filter(Receipt.created_at <= date_to)

    return query.all()


@app.get("/reports/employee-summary", response_model=list[EmployeeSummary], dependencies=[Depends(require_owner)])
def employee_summary(
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(
            Employee.id.label("employee_id"),
            Employee.full_name.label("employee_name"),
            func.coalesce(func.sum(Receipt.total_amount), 0.0).label("total_sales"),
            func.count(Receipt.id).label("receipts_count"),
        )
        .outerjoin(Receipt, Receipt.employee_id == Employee.id)
        .group_by(Employee.id, Employee.full_name)
    )

    if date_from:
        query = query.filter(Receipt.created_at >= date_from)
    if date_to:
        query = query.filter(Receipt.created_at <= date_to)

    return query.all()
