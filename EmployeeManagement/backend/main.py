import os
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import Column, Float, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./employees.db")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


class Employee(Base):
    __tablename__ = "employees"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    department = Column(String, nullable=False)
    salary = Column(Float, nullable=False)


Base.metadata.create_all(bind=engine)


class EmployeeIn(BaseModel):
    name: str
    email: str
    department: str
    salary: float


class EmployeeOut(EmployeeIn):
    id: int

    class Config:
        from_attributes = True


app = FastAPI(title="Employee Management")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_or_404(db: Session, emp_id: int) -> Employee:
    emp: Optional[Employee] = db.get(Employee, emp_id)
    if not emp:
        raise HTTPException(404, "Employee not found")
    return emp


def save(db: Session, emp: Employee) -> Employee:
    try:
        db.add(emp)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(400, "Email already exists")
    db.refresh(emp)
    return emp


@app.get("/employees", response_model=List[EmployeeOut])
def list_employees(db: Session = Depends(get_db)):
    return db.query(Employee).order_by(Employee.id).all()


@app.get("/employees/{emp_id}", response_model=EmployeeOut)
def read_employee(emp_id: int, db: Session = Depends(get_db)):
    return get_or_404(db, emp_id)


@app.post("/employees", response_model=EmployeeOut, status_code=201)
def create_employee(data: EmployeeIn, db: Session = Depends(get_db)):
    return save(db, Employee(**data.model_dump()))


@app.put("/employees/{emp_id}", response_model=EmployeeOut)
def update_employee(emp_id: int, data: EmployeeIn, db: Session = Depends(get_db)):
    emp = get_or_404(db, emp_id)
    for k, v in data.model_dump().items():
        setattr(emp, k, v)
    return save(db, emp)


@app.delete("/employees/{emp_id}", status_code=204)
def delete_employee(emp_id: int, db: Session = Depends(get_db)):
    db.delete(get_or_404(db, emp_id))
    db.commit()
