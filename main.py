from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
import os
from contextlib import asynccontextmanager

# --- PYDANTIC MODELS ---

# For User Story #8
class Profile(BaseModel):
    name: str
    email: EmailStr
    phone: str
    address: str
    skills: str

# For User Story #6 (Response Model)
class JobResponse(BaseModel):
    id: int
    name: str
    category: str
    location: str
    # This 'Alias' tells Python: "Look for 'salary_range' in the DB, 
    # but call it 'salaryRange' when sending it to the frontend."
    salaryRange: str = Field(alias="salary_range")
    startDate: str = Field(alias="start_date")
    description: str
    employer_email: Optional[str] = None

    class Config:
        from_attributes = True
        populate_by_name = True

class JobCreate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = ""
    location: Optional[str] = ""
    category: Optional[str] = ""
    salaryRange: Optional[str] = ""
    startDate: Optional[str] = ""
    employer_email: Optional[str] = None

class UserCreate(BaseModel):
    name: str
    userType: str
    email: str
    password: str

class ApplicationCreate(BaseModel):
    job_id: int
    user_email: EmailStr

class ApplicationResponse(BaseModel):
    id: int
    job_id: int
    user_email: str
    applied_at: str # You can use datetime, but str is easier for the report

# --- DATABASE SETUP ---

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Initializing Master Database for Iteration 2...")
    try:
        with engine.connect() as connection:
            # Table 1: Jobs (For Ryan #6 and Oscar #9)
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
            
            # Table 2: Profiles (For Chloe #8)
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    address TEXT,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    phone VARCHAR(20),
                    skills TEXT
                );
            """))

            # Table 3: Applications (For Oscar #10)
            # The UNIQUE constraint prevents multiple applications to the same job!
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
        print("All tables (Jobs, Profiles, Applications) verified.")
    except Exception as e:
        print(f"Lifespan Error: {e}")
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Simplified for development/demo
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- ROUTES ---

@app.get("/")
def read_root():
    return {"message": "Backend is running and Iteration 2 endpoints are live!"}

# User Story #1: Registration
@app.post("/api/register")
async def register_user(user: UserCreate):
    query = text("""
        INSERT INTO users (name, user_type, email, password)
        VALUES (:name, :user_type, :email, :password)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "name": user.name,
                "user_type": user.userType,
                "email": user.email,
                "password": user.password
            })
            connection.commit()
        return {"type": "success", "value": {"name": user.name, "email": user.email}}
    except Exception as e:
        return {"type": "failure", "msg": "User already registered or DB error", "value": {"email": user.email}}

# User Story #5: Create Job
@app.post("/api/jobs")
async def create_job(job: JobCreate):
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description, employer_email)
        VALUES (:name, :category, :location, :salary_range, :start_date, :description, :employer_email)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "name": job.name or "Untitled Job",
                "category": job.category,
                "location": job.location,
                "salary_range": job.salaryRange,
                "start_date": job.startDate,
                "description": job.description,
                "employer_email": job.employer_email
            })
            connection.commit()
        return {"type": "success", "value": {"title": job.name}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# User Story #6: Get Employer Jobs
@app.get("/api/employer/jobs", response_model=List[JobResponse])
async def get_employer_jobs(email: str):
    query = text("SELECT * FROM jobs WHERE employer_email = :email")
    try:
        with engine.connect() as connection:
            result = connection.execute(query, {"email": email})
            jobs = result.mappings().all()
        return jobs
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# User Story #8: Create Profile
@app.post("/api/profiles")
async def create_profile(profile: Profile):
    query = text("""
        INSERT INTO profiles (name, email, phone, address, skills) 
        VALUES (:name, :email, :phone, :address, :skills)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "name": profile.name,
                "email": profile.email,
                "phone": profile.phone,
                "address": profile.address,
                "skills": profile.skills
            })
            connection.commit()
        return {"type": "success", "value": {"name": profile.name, "email": profile.email}}
    except Exception as e:
        # This completes the failure response JSON for Story #8
        return {
            "type": "failure", 
            "msg": "Profile already exists", 
            "value": {"email": profile.email}
        }

# User Story #10: Submit Job Application
@app.post("/api/applications")
async def apply_for_job(app_data: ApplicationCreate):
    query = text("""
        INSERT INTO applications (job_id, user_email)
        VALUES (:job_id, :user_email)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "job_id": app_data.job_id,
                "user_email": app_data.user_email
            })
            connection.commit()
        return {"type": "success", "msg": "Application submitted!"}
    except Exception:
        # If the UNIQUE constraint fails, it means they already applied
        return {"type": "failure", "msg": "You have already applied for this job."}
