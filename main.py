from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional
import os
import time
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
                category VARCHAR(255),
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

@app.get("/api/jobs", response_model=List[JobResponse])
async def get_all_jobs():
    try:
        result = execute_with_retry(text("SELECT * FROM jobs"))
        return result.mappings().all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/jobs")
async def get_all_jobs():
    query = text("SELECT * FROM jobs")
    try:
        # 1. Open the connection
        with engine.connect() as connection:
            # 2. Execute the query
            result = connection.execute(query)
            
            # 3. THE FIX: .mappings().all() forces an immediate, 
            # eager fetch of all rows into a plain Python list.
            # This 'kills' the cursor by exhausting it right now.
            jobs_data = result.mappings().all()
            
            # 4. Convert to a standard list of dicts to be 100% safe
            final_list = [dict(row) for row in jobs_data]
            
            # Connection closes automatically here, but we have the data.
            return final_list
            
    except Exception as e:
        print(f"FETCH ERROR: {str(e)}", flush=True)
        raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")

@app.post("/api/profiles")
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
