from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text
from pydantic import BaseModel
from typing import Optional
import os

app = FastAPI()
app.state.cors_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "https://chloe-app3-backend.onrender.com"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)
app.router.redirect_slashes = False

class JobCreate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = ""
    location: Optional[str] = ""
    category: Optional[str] = ""
    salaryRange: Optional[str] = ""
    startDate: Optional[str] = ""

@app.api_route("/api/jobs", methods=["OPTIONS"])
async def handle_options():
    return {"status": "ok"}

@app.post("/api/jobs")
async def create_job(job: JobCreate):
    query = text("""
        INSERT INTO jobs (name, category, location, salary_range, start_date, description)
        VALUES (:name, :category, :location, :salary_range, :start_date, :description)
    """)
    try:
        with engine.connect() as connection:
            connection.execute(query, {
                "name": job.name or "Untitled Job",
                "category": job.category,
                "location": job.location,
                "salary_range": job.salaryRange,
                "start_date": job.startDate,
                "description": job.description
            })
        connection.commit()
        return {"status": "success"}
    except Exception as e:
        print(f"!!! RENDER DATABASE ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def read_root():
    create_table_query = text("""
        CREATE TABLE IF NOT EXISTS jobs (
            id SERIAL PRIMARY KEY,
            name TEXT,
            category TEXT,
            location TEXT,
            salary_range TEXT,
            start_date TEXT,
            description TEXT
        );
    """)
    try:
        with engine.connect() as connection:
            connection.execute(create_table_query)
            connection.commit()
            return {"status": "Database Tables Verified & Created", "developer": "Chloe Potter"}
    except Exception as e:
        return {"status": "Error", "message": str(e)}

class UserCreate(BaseModel):
    name: str
    userType: str
    email: str
    password: str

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
        return {"status": "success", "message": "User registered successfully"}
    except Exception as e:
        print(f"!!! DATABASE ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
        create_users_table = text("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name TEXT,
            user_type TEXT,
            email TEXT UNIQUE,
            password TEXT
        );
    """)

@app.on_event("startup")
def startup_event():
    # This creates BOTH tables as soon as Render starts the app
    create_tables_query = text("""
        CREATE TABLE IF NOT EXISTS jobs (
            id SERIAL PRIMARY KEY,
            name TEXT,
            category TEXT,
            location TEXT,
            salary_range TEXT,
            start_date TEXT,
            description TEXT
        );
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            name TEXT,
            user_type TEXT,
            email TEXT UNIQUE,
            password TEXT
        );
    """)
    try:
        with engine.connect() as connection:
            connection.execute(create_tables_query)
            connection.commit()
            print("Successfully created/verified database tables.")
    except Exception as e:
        print(f"Startup Table Error: {str(e)}")
    with engine.connect() as connection:
        connection.execute(create_users_table)
        connection.commit()
