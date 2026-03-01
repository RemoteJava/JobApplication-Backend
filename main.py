from fastapi import FastAPI, HTTPException, Request  # Added Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from pydantic import BaseModel, EmailStr, field_validator
from passlib.context import CryptContext
from typing import Optional
import re
import os

# --- 1. Database Setup ---
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)

app = FastAPI() # Ensure this is here!

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

class JobCreate(BaseModel):
    # We provide default None to optional fields so they don't trigger a 422
    name: Optional[str] = None
    description: str
    location: str
    category: str
    salaryRange: str
    startDate: Optional[str] = "2026-03-01"

@app.post("/api/jobs")
async def create_job(job: JobCreate, request: Request):
    # This will now work because 'jobName' or 'job_name' can be used
    final_name = job.name or "Untitled Job"
    
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description)
        VALUES (:name, :category, :location, :salary_range, :start_date, :description)
        RETURNING id
    """)

    try:
        with engine.connect() as connection:
            result = connection.execute(query, {
                "name": final_name,
                "category": job.category,
                "location": job.location,
                "salary_range": job.salaryRange,
                "start_date": job.startDate,
                "description": job.description
            })
            connection.commit()
            job_id = result.fetchone()[0]
        return {"type": "success", "value": {"id": job_id, "name": final_name, "status": "created"}}
    except Exception as e:
        print(f"!!! RENDER DATABASE ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail="Database Error")

@app.get("/")
    def read_root():
        create_table_query = text("""
            CREATE TABLE IF NOT EXISTS jobs (id SERIAL PRIMARY KEY, name TEXT, category TEXT, location TEXT, salary_range TEXT, start_date TEXT, description TEXT);
        """)
    try:
        with engine.connect() as connection:
            connection.execute(create_table_query)
            connection.commit()
            return {"status": "Database Tables Verified & Created", "developer": "Chloe Potter"}
        except Exception as e:
            return {"status": "Error", "message": str(e)}
