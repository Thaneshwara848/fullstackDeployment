import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import get_connection

load_dotenv()

app = FastAPI(title="Employee Management")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "FastAPI is running"}


@app.get("/test-db")
def test_database():
    db = get_connection()
    db.close()
    return {"message": "TiDB Cloud connected successfully"}


@app.get("/employees")
def get_employees():
    db = get_connection()
    cursor = None

    try:
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Employee")
        return cursor.fetchall()
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            db.close()
