Stand Up Meeting Report: Release 2, Iteration 1 - Week 2
Student: Chloe Catherine Potter

Role: Backend Developer

User Story #9 - A job seeker views a list of jobs based on any combination of job name, description keywords, and salary.

Back End Development Tasks

API Endpoint Development: Create a GET /api/jobs web service in FastAPI that accepts query parameters for keyword and salary. (1.0 days) — 100% Complete

Database Search Logic: Implement a dynamic PostgreSQL query using ILIKE to search the Name, Description, and Category columns for matches. (0.5 days) — 100% Complete

Success Response Implementation: Configure API to return a 200 OK status and JSON array matching the frontend table layout. (0.5 days) — 100% Complete

Failure Response Implementation: Implement a try-except block to catch database connection errors and return a 500 Internal Server Error. (0.5 days) — 100% Complete

Issues and Progress Notes:

Security & Authentication: I have reviewed the new guidelines regarding Authentication and Authorization. For future iterations, I am evaluating the use of JWT (JSON Web Tokens) versus Session IDs to secure the /api/jobs path and establish user profiles upon login.

Acceptance Testing: I have successfully implemented "Negative" test cases in the Codespace to ensure that database connection failures trigger the required Failure Response (500 Error), fulfilling the instructor's requirement for robust error handling.

Team Coordination: I have defined the JSON return schema (name, location, start_date, salary_range) to ensure a 1:1 sync with Oscar’s existing frontend table layout for Story #9.

Interface Definitions - Release 2, Iteration 1
User Story #9
Story: A job seeker views a list of jobs based on any combination of job category, location, start date, and salary. The list includes name, location, start date and salary range.

Path: /api/jobs

Method: GET

Parameters: keyword (String), salary (Integer)

Successful Response
Status: 200 OK

JSON
{
  "type": "success",
  "value": [
    {
      "name": "Software Engineer",
      "location": "Dallas, TX",
      "start_date": "2026-05-01",
      "salary_range": "$80,000 - $100,000"
    },
    {
      "name": "Data Analyst",
      "location": "Remote",
      "start_date": "2026-06-15",
      "salary_range": "$70,000 - $90,000"
    }
  ]
}
Failure Response
Status: 500 Internal Server Error

JSON
{
  "type": "failure",
  "msg": "Database connection failed. Unable to retrieve job listings.",
  "status_code": 500
}
