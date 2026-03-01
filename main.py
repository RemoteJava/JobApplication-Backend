from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from pydantic import BaseModel, EmailStr, field_validator
from passlib.context import CryptContext
from typing import Optional
import re
import os

# --- 1. Database Setup ---
# This uses the Render Environment Variable we fixed earlier
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")

# If using PostgreSQL, we need the +psycopg2 driver
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Password hashing setup
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# --- 2. Data Models ---
class UserRegister(BaseModel):
    full_name: str
    email: EmailStr
    password: str

    @field_validator('full_name')
    @classmethod
    def validate_name(cls, v):
        if not re.match(r"^[a-zA-Z0-9 ]{2,20}$", v):
            raise ValueError('Name must be 2-20 alphanumeric characters')
        return v

    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if not (8 <= len(v) <= 20):
            raise ValueError('Password must be 8-20 characters')
        if not re.search(r"[A-Z]", v) or not re.search(r"[a-z]", v) or not re.search(r"[0-9]", v):
            raise ValueError('Password must contain 1 Upper, 1 Lower, and 1 Number')
        return v


class JobCreate(BaseModel):
    jobName: str
    description: str
    location: str
    category: str
    salaryRange: str
    startDate: Optional[str] = "2026-03-01"


# --- 3. Routes ---
@app.post("/api/register")
def register_user(user: UserRegister):
    hashed_pwd = pwd_context.hash(user.password)

    query = text("""
        INSERT INTO users (name, email, password_hash)
        VALUES (:full_name, :email, :password_hash)
    """)
    
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "full_name": user.full_name,
                "email": user.email,
                "password_hash": hashed_pwd
            })
            connection.commit()
        return {"status": "success", "message": "User registered successfully!"}
    
    except Exception as e:
        if "unique constraint" in str(e).lower():
            raise HTTPException(status_code=400, detail="Email already registered")
        raise HTTPException(status_code=500, detail="Database error")


@app.post("/api/jobs")
def create_job(job: JobCreate):
    body = await request.json()
    print(f"RYAN IS SENDING: {body}")
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description)
        VALUES (:name, :category, :location, :salary_range, :start_date, :description)
        RETURNING id
    """)

    try:
        with engine.connect() as connection:
            result = connection.execute(query, {
                "name": job.jobName,         # Updated to match class
                "category": job.category,
                "location": job.location,
                "salary_range": job.salaryRange,
                "start_date": job.startDate,
                "description": job.description # Updated to match class
            })
            connection.commit()
            job_id = result.fetchone()[0]
        return {"type": "success", "value": {"id": job_id, "name": job.jobName, "status": "created"}}
    except Exception as e:
        print(f"DB Error: {e}")
        raise HTTPException(status_code=500, detail="Database error")


@app.get("/")
def read_root():
    # This block creates the tables in Postgres if they are missing
    try:
        with engine.connect() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY, 
                    name TEXT, 
                    email TEXT UNIQUE, 
                    password_hash TEXT
                )
            """))
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id SERIAL PRIMARY KEY, 
                    name TEXT, 
                    category TEXT, 
                    location TEXT, 
                    salary_range TEXT, 
                    start_date TEXT, 
                    description TEXT
                )
            """))
            conn.commit()
        return {"status": "Database Tables Verified", "developer": "Chloe Potter"}
    except Exception as e:
        return {"status": "Error creating tables", "error": str(e)}
        
