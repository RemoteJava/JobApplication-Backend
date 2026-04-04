# ITSE-2374 Spring 2026: APP_3 Backend
**Lead Developer:** Chloe Potter

## Project Overview
APP_3 is a full-stack web application designed to connect job seekers with potential employers. This repository contains the **Python FastAPI** backend logic, including database management, user authentication, and profile services.

## Tech Stack
* **Language:** Python 3.x
* **Framework:** FastAPI
* **Database:** SQLite (SQLAlchemy ORM)
* **Security:** Password hashing with Passlib (bcrypt)
🌐 API Integration Guide
The backend for this project is live on Render. Use the following base URL for all frontend requests:
https://chloe-app3-backend.onrender.com
📖 Interactive Documentation
You can test JSON responses and view the full data schema in real-time at the link below:
👉 Swagger / Interactive API Docs
👤 User Registration (Oscar)
Endpoint: POST /api/register
Required Fields: username, password, email
Integration Example (Fetch):
javascript
const registerUser = async (userData) => {
  const response = await fetch('https://chloe-app3-backend.onrender.com', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(userData)
  });
  return response.json();
};
Use code with caution.

💼 Job Creation (Ryan)
Endpoint: POST /api/jobs
Model Sync: Ensure you use camelCase for all fields.
Integration Example (Axios):
javascript
import axios from 'axios';

const createJob = async (jobData) => {
  // Fields: title, salaryRange, jobType, description
  const response = await axios.post('https://chloe-app3-backend.onrender.com', jobData);
  return response.data;
};
Use code with caution.

💡 Implementation Tips
CORS: If you receive a "Cross-Origin" error in your browser console, please notify the backend lead so your frontend URL can be whitelisted.
Headers: Always include 'Content-Type': 'application/json' for POST requests to ensure the server can parse your data.
Success Status: Successful requests will return a 200 or 201 OK status code.

## Release 2, Iteration 1 - Standup Meeting Report (Due 4/8)

**Developer:** Chloe Catherine Potter  
**Role:** Backend Developer  
**Date:** April 8, 2026  

### 1. Progress Report
* **User Story #9 (Job Seeker List):** * **Status:** 85% Complete.
    * **Completed:** Established the `GET /api/applications/{email}` endpoint and successfully linked the PostgreSQL database on Render.
    * **In Progress:** Refining the JSON failure responses (error handling) to ensure the frontend can catch connection issues gracefully as per instructor feedback.
* **API Documentation:** Started drafting the interface definitions for Oscar (Frontend) to ensure seamless connectivity for the upcoming demo.

### 2. Issues & Blockers
* **Connectivity Testing:** Currently testing the latency between the Render database and the local development environment to ensure the "Backend Unavailable" catch works correctly in the code.
* **Dependencies:** Waiting on final confirmation from the team regarding any additional fields needed in the job list JSON object.

### 3. Plan for Next Steps
* Complete the error-handling logic for Story #9 by 4/10.
* Post final Interface Definitions to the Team Discussion Board by 4/13.
* Coordinate with Oscar to verify the front-to-back connectivity for the bonus points.
