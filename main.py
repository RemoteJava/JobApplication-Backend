from fastapi import FastAPI, HTTPException, status, Header, Depends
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
    name: str = Field(..., min_length=1)
    email: EmailStr 
    userType: str = Field("Job Seeker", alias="userType") 
    password: str = Field(..., min_length=8) 
    phone: str = Field(..., min_length=10)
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

# This is the class you were missing!
class ApplicationCreate(BaseModel):
    job_id: int
    user_email: EmailStr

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

# --- DATABASE SETUP ---

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(
    DATABASE_URL, 
    pool_pre_ping=True,
    poolclass=NullPool, 
    connect_args={
        "sslmode": "require",
        "connect_timeout": 10
    }
)

API_KEY_SECRET = "ITSE-2374-SECRET-KEY"

# Fixed: Removed the 'await' from the definition name
async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY_SECRET:
        raise HTTPException(
            status_code=401, 
            detail="Unauthorized: Invalid API Key"
        )
    return x_api_key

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
                category VARCHAR(255),  -- Changed from 'keyword' to 'category'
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

@app.get("/api/jobs")
async def search_jobs(
    category: str = None, 
    location: str = None, 
    start_date: str = None, 
    salary: str = None
):
    query_str = "SELECT * FROM jobs WHERE 1=1"
    params = {}

    if category:
        query_str += " AND category ILIKE :category"
        params["category"] = f"%{category}%"
    
    if location:
        query_str += " AND location ILIKE :location"
        params["location"] = f"%{location}%"

    if start_date:
        query_str += " AND start_date ILIKE :start_date"
        params["start_date"] = f"%{start_date}%"

    if salary:
        query_str += " AND salary_range ILIKE :salary"
        params["salary"] = f"%{salary}%"

    try:
        # We use text() to wrap our query string
        query = text(query_str)
        
        # We call the retry helper we built earlier to handle the SSL drops
        result = execute_with_retry(query, params)
        
        # Convert the results to a list of dicts for the JSON response
        jobs = [dict(row) for row in result.mappings().all()]
        return jobs 

    except Exception as e:
        print(f"!!! SEARCH ERROR: {e} !!!", flush=True)
        raise HTTPException(
            status_code=500, 
            detail=f"Database is waking up or busy. Please try your request again in 5 seconds. (Error: {str(e)})"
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
        # 1. Fetch the jobs the user has applied for
        query = text("""
            SELECT j.* FROM jobs j
            JOIN final_applications a ON j.id = a.job_id
            WHERE a.user_email = :email
        """)
        
        with engine.connect() as connection:
            result = connection.execute(query, {"email": email})
            user_jobs = [dict(row) for row in result.mappings().all()]
            
        if not user_jobs:
            # 2. Success Case: User exists but has 0 applications
            return []
            
        return user_jobs

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database connection failed: {str(e)}"
        )

# 1. Add the Response Model
class ApplicantResponse(BaseModel):
    name: str
    location: Optional[str] = "N/A"
    phone: str
    email: EmailStr

# 2. The Route Implementation
@app.get("/api/jobs/{job_id}/applicants", response_model=List[ApplicantResponse])
async def get_job_applicants(job_id: int):
    query = text("""
        SELECT p.name, p.address as location, p.phone, p.email
        FROM profiles p
        JOIN final_applications a ON p.email = a.user_email
        WHERE a.job_id = :job_id
    """)
    
    try:
        # 1. Open the connection manually for GET requests to keep the cursor open
        with engine.connect() as connection:
            result = connection.execute(query, {"job_id": job_id})
            # 2. IMMEDIATELY convert to a list of dicts while inside the 'with' block
            applicants = [dict(row) for row in result.mappings().all()]
            
        return applicants 

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={"type": "failure", "msg": "Failed to fetch applicants", "error_info": str(e)}
        )

@app.post("/api/applications", status_code=201)
async def apply_for_job(application: ApplicationCreate, x_api_key: str = Header(...)):
    await verify_api_key(x_api_key)

    with engine.connect() as connection:
        # Check Job
        job_check = connection.execute(
            text("SELECT id FROM jobs WHERE id = :job_id"), 
            {"job_id": application.job_id}
        ).fetchone()
        
        if not job_check:
            raise HTTPException(status_code=404, detail=f"Job ID {application.job_id} not found.")

        # Check Profile
        user_check = connection.execute(
            text("SELECT email FROM profiles WHERE email = :email"), 
            {"email": application.user_email}
        ).fetchone()
        
        if not user_check:
            raise HTTPException(status_code=404, detail="User profile not found.")

        # Duplicate Check
        dup_check = connection.execute(
            text("SELECT 1 FROM final_applications WHERE job_id = :j AND user_email = :e"),
            {"j": application.job_id, "e": application.user_email}
        ).fetchone()

        if dup_check:
            raise HTTPException(status_code=400, detail="Already applied.")

        # INSERT
        connection.execute(
            text("INSERT INTO final_applications (job_id, user_email) VALUES (:j, :e)"),
            {"j": application.job_id, "e": application.user_email}
        )
        connection.commit() # Important for PostgreSQL!

    return {"type": "success", "msg": "Application submitted"}

@app.post("/api/seed")
async def seed_database():
    # This matches the 'Expected Result' in your Test Case #2 document
    execute_with_retry(text("""
        INSERT INTO jobs (id, name, category, location, salary_range, start_date, description, employer_email)
        VALUES (1, 'Software Engineer', 'Technology', 'Dallas', '95000', '2026-06-01', 'Full-stack development role', 'hr@techcorp.com')
        ON CONFLICT (id) DO UPDATE SET
            category = EXCLUDED.category,
            salary_range = EXCLUDED.salary_range,
            description = EXCLUDED.description,
            employer_email = EXCLUDED.employer_email;
    """))
    return {"message": "Database seeded for Test Case #2!"}
