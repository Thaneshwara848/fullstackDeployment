
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from mysql.connector import IntegrityError

from database import get_connection

load_dotenv()

app = FastAPI(title="Employee Management")

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ORIGINS", "http://localhost:5173"
    ).split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


# Employee Model
class Employee(BaseModel):
    eid: int
    name: str
    age: int
    salary: float
    designation: str


# Home API
@app.get("/")
def home():
    return {"message": "FastAPI is running"}


# Test Database Connection
@app.get("/test-db")
def test_database():
    db = get_connection()
    db.close()

    return {"message": "TiDB Cloud connected successfully"}


# 1. GET ALL EMPLOYEES
@app.get("/employees")
def get_employees():
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM Employee")
        return cursor.fetchall()

    finally:
        cursor.close()
        db.close()


# 2. GET EMPLOYEE BY ID
@app.get("/employees/{eid}")
def get_employee(eid: int):
    db = get_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT * FROM Employee WHERE eid = %s",
            (eid,)
        )

        employee = cursor.fetchone()

        if employee is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        return employee

    finally:
        cursor.close()
        db.close()


# 3. ADD EMPLOYEE
@app.post("/employees", status_code=201)
def add_employee(employee: Employee):
    db = get_connection()
    cursor = db.cursor()

    try:
        query = """
            INSERT INTO Employee
            (eid, name, age, salary, designation)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (
            employee.eid,
            employee.name,
            employee.age,
            employee.salary,
            employee.designation
        )

        cursor.execute(query, values)
        db.commit()

        return {"message": "Employee added successfully"}

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Employee ID already exists"
        )

    finally:
        cursor.close()
        db.close()


# 4. UPDATE EMPLOYEE
@app.put("/employees/{eid}")
def update_employee(eid: int, employee: Employee):
    db = get_connection()
    cursor = db.cursor()

    try:
        if eid != employee.eid:
            raise HTTPException(
                status_code=400,
                detail="Employee IDs must match"
            )

        cursor.execute(
            "SELECT eid FROM Employee WHERE eid = %s",
            (eid,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        query = """
            UPDATE Employee
            SET name = %s,
                age = %s,
                salary = %s,
                designation = %s
            WHERE eid = %s
        """

        values = (
            employee.name,
            employee.age,
            employee.salary,
            employee.designation,
            eid
        )

        cursor.execute(query, values)
        db.commit()

        return {"message": "Employee updated successfully"}

    finally:
        cursor.close()
        db.close()


# 5. DELETE EMPLOYEE BY ID
@app.delete("/employees/{eid}")
def delete_employee(eid: int):
    db = get_connection()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM Employee WHERE eid = %s",
            (eid,)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Employee not found"
            )

        db.commit()

        return {"message": "Employee deleted successfully"}

    finally:
        cursor.close()
        db.close()


# 6. DELETE ALL EMPLOYEES
@app.delete("/employees")
def delete_all_employees():
    db = get_connection()
    cursor = db.cursor()

    try:
        cursor.execute("DELETE FROM Employee")

        count = cursor.rowcount

        db.commit()

        return {
            "message": "All employees deleted successfully",
            "deleted_count": count
        }

    finally:
        cursor.close()
        db.close()
