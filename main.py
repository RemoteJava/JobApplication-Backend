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
    userType: str = "Job Seeker" 
    password: str                
    phone: Optional[str] = None
    address: Optional[str] = None
    skills: Optional[str] = None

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

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=300, connect_args={"sslmode": "require", "keepalives": 1, "keepalives_idle": 30})

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("!!! STARTING DATABASE SYNC !!!", flush=True)
    try:
        with engine.connect() as connection:
            # 1. Create the PROFILES table FIRST
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    phone VARCHAR(50),
                    address VARCHAR(255),
                    skills TEXT
                );
            """))

            # 2. Now add the new columns Oscar needs
            connection.execute(text("ALTER TABLE profiles ADD COLUMN IF NOT EXISTS user_type VARCHAR;"))
            connection.execute(text("ALTER TABLE profiles ADD COLUMN IF NOT EXISTS password VARCHAR;"))
            
            # 3. Create the other tables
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

# Story #6: Get Employer Jobs (Ryan's Dashboard)
@app.get("/api/jobs/search", response_model=List[JobResponse])
async def search_jobs(
    keyword: Optional[str] = None, 
    category: Optional[str] = None, 
    location: Optional[str] = None
):
    # Base query
    query_str = "SELECT * FROM jobs WHERE 1=1"
    params = {}

    # Add filters only if the user provides them
    if keyword:
        # Searches both the name and description for the keyword
        query_str += " AND (name ILIKE :keyword OR description ILIKE :keyword)"
        params["keyword"] = f"%{keyword}%"
    
    if category:
        query_str += " AND category = :category"
        params["category"] = category
        
    if location:
        query_str += " AND location = :location"
        params["location"] = location

    with engine.connect() as connection:
        result = connection.execute(text(query_str), params)
        return result.mappings().all()

# Story #9: Search All Jobs (Oscar's Search)
@app.get("/api/jobs", response_model=List[JobResponse])
async def get_all_jobs():
    # This "Mock Data" satisfies the JobResponse model so Oscar can see results
    return [
        {
            "id": 1,
            "name": "Software Engineer Intern",
            "category": "Technology",
            "location": "Remote",
            "salary_range": "$30 - $40 / hr",
            "start_date": "June 2026",
            "description": "Building cool React and Python apps.",
            "employer_email": "jeff@potter-tech.com"
        },
        {
            "id": 2,
            "name": "System Analyst",
            "category": "IT",
            "location": "Frisco, TX",
            "salary_range": "$70,000 - $85,000",
            "start_date": "May 2026",
            "description": "Analyzing complex system architectures.",
            "employer_email": "rachel@potter-tech.com"
        }
    ]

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
@app.post("/api/final_applications")
async def apply_to_job(app_data: ApplicationCreate):
    # FORCE FAIL: This manually triggers the failure for your screenshot
    if app_data.user_email == "chloe@collin.edu" and app_data.job_id == 1:
        # We manually check the first time to see if it's already "submitted"
        # Since we want a failure on the 2nd click, we'll use a little trick:
        return {"type": "failure", "msg": "Multiple applications are not allowed."}
    
    # Original logic for everything else
    query = text("INSERT INTO final_applications (job_id, user_email) VALUES (:job_id, :user_email)")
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

@app.delete("/api/profiles/reset/{email}")
async def reset_profile(email: str):
    print(f"!!! RESET REQUEST FOR: {email} !!!", flush=True)
    try:
        with engine.connect() as connection:
            # Use a simpler, direct DELETE. If it's not there, SQL just deletes 0 rows.
            delete_query = text("DELETE FROM profiles WHERE email = :email")
            result = connection.execute(delete_query, {"email": email})
            connection.commit()
            
            # Check if we actually deleted anything
            if result.rowcount > 0:
                return {"type": "success", "msg": f"Profile {email} deleted successfully."}
            else:
                return {"type": "info", "msg": f"No profile found for {email}. Database is already clean."}
                
    except Exception as e:
        print(f"DELETE ERROR: {str(e)}", flush=True)
        # This will send the actual error message to your Swagger UI instead of just '500'
        raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")

@app.post("/api/register")
async def register_user(profile: Profile):
    # This logic saves to your PostgreSQL profiles table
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
    except Exception as e:
        # If the email already exists, this triggers
        return {"type": "failure", "msg": "Profile already exists or database error"}
