from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
import os
import time
from contextlib import asynccontextmanager
import copy

# --- PYDANTIC MODELS ---

class Profile(BaseModel):
    name: str = Field(..., min_length=1) # "..." means it is REQUIRED
    email: EmailStr # Automatically validates the @ and domain
    userType: str = Field("Job Seeker", alias="userType") 
    password: str = Field(..., min_length=8) 
    phone: str = Field(..., min_length=10) # Required for the professor's "Invalid Phone" test
    address: Optional[str] = None
    skills: Optional[str] = None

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

# Using NullPool to force fresh connections and prevent stale SSL sessions
engine = create_engine(
    DATABASE_URL, 
    poolclass=NullPool, 
    connect_args={
        "sslmode": "require",
        "connect_timeout": 10
    }
)

# --- THE RETRY HELPER ---
# This is the "Nuclear Fix" for the SSL connection errors
def execute_with_retry(query, params=None):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            with engine.connect() as connection:
                result = connection.execute(query, params or {})
                connection.commit()
                return result
        except Exception as e:
            error_str = str(e)
            # If it's an SSL or Operational error, we wait a moment and try again
            if ("SSL connection" in error_str or "OperationalError" in error_str) and attempt < max_retries - 1:
                print(f"!!! Database busy/sleeping. Retrying attempt {attempt + 1}... !!!", flush=True)
                time.sleep(1) 
                continue
            raise e

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("!!! STARTING DATABASE SYNC !!!", flush=True)
    try:
        # Use retry helper even for startup tables
        execute_with_retry(text("""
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

        execute_with_retry(text("""
            CREATE TABLE IF NOT EXISTS jobs (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255) NOT NULL,
                keyword VARCHAR(255),
                location VARCHAR(255),
                salary_range VARCHAR(255),
                start_date VARCHAR(255),
                description TEXT,
                employer_email VARCHAR(255)
            );
        """))
        
        execute_with_retry(text("""
            CREATE TABLE IF NOT EXISTS final_applications (
                id SERIAL PRIMARY KEY,
                job_id INTEGER NOT NULL,
                user_email VARCHAR(255) NOT NULL,
                UNIQUE(job_id, user_email)
            );
        """))
        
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

# 1. This is a regular function, NOT async
def fetch_jobs_sync():
    with engine.connect() as connection:
        # We use a raw result and immediate list conversion
        result = connection.execute(text("SELECT * FROM jobs"))
        # We fetch every single row and turn it into a plain list of dicts 
        # inside the 'with' block where the cursor is guaranteed to be open.
        data = [dict(row) for row in result.mappings().all()]
        return data

# 2. This is your FastAPI route
@app.post("/api/jobs")
async def create_job(job: JobCreate): # Assuming you have a 'Job' Pydantic model
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description, employer_email)
        VALUES (:name, :category, :location, :salaryRange, :startDate, :description, :employer_email)
    """)
    try:
        execute_with_retry(query, job.dict())
        return {"type": "success", "msg": "Job Posted"}
    except Exception as e:
        print(f"POST JOB ERROR: {str(e)}", flush=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/jobs")
async def get_jobs(keyword: str = None, salary: int = 0):
    # Task 4: Start of the Failure Response Implementation
    try:
        # Task 1 & 2: API Setup and Dynamic SQL Logic
        query = "SELECT job_name, location, start_date, salary_range FROM jobs WHERE 1=1"
        params = {}

        if keyword:
            # Using ILIKE for the "Keyword" requirement (matches Oscar's frontend)
            query += " AND (job_name ILIKE :kw OR description ILIKE :kw)"
            params["kw"] = f"%{keyword}%"
        
        if salary:
            query += " AND salary_min >= :sal"
            params["sal"] = salary

        # Task 3: Success Response (Fetching the data)
        jobs = await database.fetch_all(query=query, values=params)
        return jobs  # This returns the 200 OK status automatically

    except Exception as e:
        # Task 4: Returning the Failure Response if DB is down
        raise HTTPException(
            status_code=500, 
            detail="Database connection failed. Please try again later."
        )

@app.post("/api/profiles")
async def register_user(profile: Profile):
    # The professor specifically asked for phone number and email validation.
    # Pydantic (EmailStr) handles the email. Let's manually check the phone digits:
    phone_digits = "".join(filter(str.isdigit, profile.phone))
    if len(phone_digits) < 10:
        raise HTTPException(
            status_code=400, 
            detail="Invalid phone number. Must contain at least 10 digits."
        )

    query = text("""
        INSERT INTO profiles (name, email, user_type, password, phone, address, skills)
        VALUES (:name, :email, :userType, :password, :phone, :address, :skills)
    """)
    
    try:
        execute_with_retry(query, {
            "name": profile.name,
            "email": profile.email,
            "userType": profile.userType,
            "password": profile.password,
            "phone": profile.phone,
            "address": profile.address,
            "skills": profile.skills
        })
        return {"status": "success", "message": "Profile created successfully"}

    except Exception as e:
        # Task 4: Failure Response Implementation
        if "unique constraint" in str(e).lower():
            raise HTTPException(status_code=400, detail="A profile with this email already exists.")
        
        raise HTTPException(
            status_code=500, 
            detail="Database connection failed. Unable to save profile."
        )
@app.post("/api/register")
async def register_user(profile: Profile):
    query = text("""
        INSERT INTO profiles (name, email, user_type, password, phone, address, skills)
        VALUES (:name, :email, :userType, :password, :phone, :address, :skills)
    """)
    try:
        execute_with_retry(query, {
            "name": profile.name,
            "email": profile.email,
            "userType": profile.userType,
            "password": profile.password,
            "phone": profile.phone,
            "address": profile.address,
            "skills": profile.skills
        })
        return {"type": "success", "value": {"email": profile.email}}
    except Exception:
        # Most common cause for register failure is duplicate email
        return {"type": "failure", "msg": "Profile already exists"}

@app.delete("/api/profiles/reset/{email}")
async def reset_profile(email: str):
    try:
        query = text("DELETE FROM profiles WHERE email = :email")
        result = execute_with_retry(query, {"email": email})
        
        if result.rowcount > 0:
            return {"type": "success", "msg": f"Profile {email} deleted."}
        return {"type": "info", "msg": "Database already clean."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/profiles/{email}", response_model=Profile)
async def get_profile(email: str):
    query = text("SELECT * FROM profiles WHERE email = :email")
    try:
        # We handle the connection manually here to ensure the cursor stays open 
        # long enough to grab the data
        with engine.connect() as connection:
            result = connection.execute(query, {"email": email})
            profile_data = result.mappings().first()
            
            if profile_data:
                # We return a dictionary that FastAPI will turn into the Profile model
                return dict(profile_data)
        
        raise HTTPException(status_code=404, detail="Profile not found")
    except Exception as e:
        print(f"GET ERROR: {str(e)}", flush=True)
        # If it's a connection error, it will trigger the retry logic if you 
        # use the helper, but for a GET, a standard connection is usually fine.
        raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")

@app.get("/api/applications/{email}")
async def get_applications(email: str):
    try:
        # 1. Attempt to connect and fetch from PostgreSQL
        # jobs = await database.fetch_all(query=query, values={"email": email})
        
        if not jobs:
            # 2. Success Case: User exists but has 0 applications
            # Return an empty list so the front-end can show "No jobs found"
            return []
            
        return jobs

    except Exception as e:
        # 3. Failure Case: Database is down or connection failed
        # This fulfills the "failure response" task for your instructor
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database connection failed. Please try again later."
        )
