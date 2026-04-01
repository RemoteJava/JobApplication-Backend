from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
import os
from contextlib import asynccontextmanager

# --- PYDANTIC MODELS ---

class Profile(BaseModel):
    name: str
    email: EmailStr
    userType: str = Field("Job Seeker", alias="userType") 
    password: str 
    phone: Optional[str] = None
    address: Optional[str] = None
    skills: Optional[str] = None

    class Config:
        populate_by_name = True

class JobCreate(BaseModel):
    name: str
    category: str
    location: str
    salaryRange: str = Field(..., alias="salaryRange")
    startDate: str = Field(..., alias="startDate")
    description: str
    employer_email: EmailStr

class JobResponse(BaseModel):
    id: int
    name: str
    category: str
    location: str
    salaryRange: str = Field(alias="salary_range")
    startDate: str = Field(alias="start_date")
    description: str
    employer_email: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True

class ApplicationCreate(BaseModel):
    job_id: int
    user_email: EmailStr

# --- DATABASE SETUP ---

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Added NullPool and SSL require to prevent the 500 OperationalError
engine = create_engine(
    DATABASE_URL, 
    poolclass=NullPool, 
    connect_args={"sslmode": "require"}
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("!!! STARTING DATABASE SYNC !!!", flush=True)
    try:
        with engine.connect() as connection:
            # Create PROFILES with all columns from the start to avoid ALTER errors
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    user_type VARCHAR(50),
                    password VARCHAR(255),
                    phone VARCHAR(50),
                    address VARCHAR(255),
                    skills TEXT
                );
            """))

            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    category VARCHAR(255),
                    location VARCHAR(255),
                    salary_range VARCHAR(255),
                    start_date VARCHAR(255),
                    description TEXT,
                    employer_email VARCHAR(255)
                );
            """))
            
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS final_applications (
                    id SERIAL PRIMARY KEY,
                    job_id INTEGER NOT NULL,
                    user_email VARCHAR(255) NOT NULL,
                    UNIQUE(job_id, user_email)
                );
            """))
            
            connection.commit()
        print("!!! DATABASE FULLY SYNCED !!!", flush=True)
    except Exception as e:
        print(f"Startup Error: {e}", flush=True)
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ROUTES ---

@app.get("/api/jobs", response_model=List[JobResponse])
async def get_all_jobs():
    with engine.connect() as connection:
        result = connection.execute(text("SELECT * FROM jobs"))
        return result.mappings().all()

@app.post("/api/jobs")
async def create_job(job: JobCreate):
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description, employer_email)
        VALUES (:name, :category, :location, :salaryRange, :startDate, :description, :employer_email)
    """)
    with engine.connect() as connection:
        connection.execute(query, {
            "name": job.name,
            "category": job.category,
            "location": job.location,
            "salaryRange": job.salaryRange,
            "startDate": job.startDate,
            "description": job.description,
            "employer_email": job.employer_email
        })
        connection.commit()
    return {"type": "success", "msg": "Job Posted"}

@app.post("/api/profiles")
@app.post("/api/register") # Combined for Oscar and your Story #8
async def register_user(profile: Profile):
    query = text("""
        INSERT INTO profiles (name, email, user_type, password, phone, address, skills)
        VALUES (:name, :email, :userType, :password, :phone, :address, :skills)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "name": profile.name,
                "email": profile.email,
                "userType": profile.userType,
                "password": profile.password,
                "phone": profile.phone,
                "address": profile.address,
                "skills": profile.skills
            })
            connection.commit()
        return {"type": "success", "value": {"email": profile.email}}
    except Exception:
        return {"type": "failure", "msg": "Profile already exists"}

@app.delete("/api/profiles/reset/{email}")
async def reset_profile(email: str):
    try:
        with engine.connect() as connection:
            delete_query = text("DELETE FROM profiles WHERE email = :email")
            result = connection.execute(delete_query, {"email": email})
            connection.commit()
            
            if result.rowcount > 0:
                return {"type": "success", "msg": f"Profile {email} deleted."}
            return {"type": "info", "msg": "Database already clean."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
