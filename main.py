from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
import os
from contextlib import asynccontextmanager

# --- PYDANTIC MODELS ---

# User Story #8: Profile
class Profile(BaseModel):
    name: str
    email: EmailStr
    phone: str
    address: str
    skills: str

# User Story #5 & #6: Job Schema (Standardized for Ryan & Oscar)
class JobCreate(BaseModel):
    name: str = Field(..., alias="name")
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

# User Story #10: Applications (New for Oscar!)
class ApplicationCreate(BaseModel):
    job_id: int
    user_email: EmailStr

# --- DATABASE SETUP ---

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Database for All Team Stories...")
    try:
        with engine.connect() as connection:
            # Table: Jobs ( Ryan #6 & Oscar #9 )
            connection.execute(text("DROP TABLE IF EXISTS applications CASCADE;"))
            connection.execute(text("DROP TABLE IF EXISTS profiles CASCADE;"))
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS jobs (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255),
                    category VARCHAR(255),
                    location VARCHAR(255),
                    salary_range VARCHAR(255),
                    start_date VARCHAR(255),
                    description TEXT,
                    employer_email VARCHAR(255)
                );
            """))
            # Table: Profiles ( Chloe #8 )
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    phone VARCHAR(20),
                    address TEXT,
                    skills TEXT
                );
            """))
            # Table: Applications ( Oscar #10 )
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS applications (
                    id SERIAL PRIMARY KEY,
                    job_id INTEGER NOT NULL,
                    user_email VARCHAR(255) NOT NULL,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(job_id, user_email) 
                );
            """))
            connection.commit()
        print("All tables synced successfully.")
    except Exception as e:
        print(f"Lifespan Error: {e}")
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

# Story #6: Get Employer Jobs (Ryan's Dashboard)
@app.get("/api/employer/jobs", response_model=List[JobResponse])
async def get_employer_jobs(email: str):
    query = text("SELECT * FROM jobs WHERE employer_email = :email")
    with engine.connect() as connection:
        result = connection.execute(query, {"email": email})
        return result.mappings().all()

# Story #9: Search All Jobs (Oscar's Search)
@app.get("/api/jobs", response_model=List[JobResponse])
async def get_all_jobs():
    query = text("SELECT * FROM jobs")
    with engine.connect() as connection:
        result = connection.execute(query)
        return result.mappings().all()

# Story #5: Post Job
@app.post("/api/jobs")
async def create_job(job: JobCreate):
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description, employer_email)
        VALUES (:name, :category, :location, :salaryRange, :startDate, :description, :employer_email)
    """)
    with engine.connect() as connection:
        connection.execute(query, job.model_dump())
        connection.commit()
    return {"type": "success", "msg": "Job Posted"}

# Story #10: Apply for Job (Oscar's Right-Click)
@app.post("/api/applications")
async def apply_to_job(app_data: ApplicationCreate):
    query = text("INSERT INTO applications (job_id, user_email) VALUES (:job_id, :user_email)")
    try:
        with engine.connect() as connection:
            connection.execute(query, {"job_id": app_data.job_id, "user_email": app_data.user_email})
            connection.commit()
        return {"type": "success", "msg": "Application submitted!"}
    except Exception:
        return {"type": "failure", "msg": "Multiple applications are not allowed."}

# Story #8: Profile Creation
@app.post("/api/profiles")
async def create_profile(profile: Profile):
    query = text("INSERT INTO profiles (name, email, phone, address, skills) VALUES (:n, :e, :p, :a, :s)")
    try:
        with engine.connect() as connection:
            connection.execute(query, {"n":profile.name, "e":profile.email, "p":profile.phone, "a":profile.address, "s":profile.skills})
            connection.commit()
        return {"type": "success", "value": {"email": profile.email}}
    except Exception:
        return {"type": "failure", "msg": "Profile already exists"}
