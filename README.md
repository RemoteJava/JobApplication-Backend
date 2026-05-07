User Story #9 - Filtered Job Search
As a job seeker, I want to view a list of jobs based on any combination of job category, location, start date, and salary. The list includes name, location, start date and salary range.

Back-End Development Tasks

Update JobResponse model to remove employer_email per professor feedback to ensure data privacy. (2 days) - 100% Complete

Refactor search endpoint logic to use category as a filter instead of "keyword." (1 day) - 100% Complete

Implement start_date and salary as active query parameters in the SQL filter logic. (2 days) - 100% Complete

Verify that the JSON response includes exactly: name, location, start date, and salary range. (1 day) - 100% Complete

User Story #7 - View Applicants
As a recruiter, I want to view a list of applicants for a specific job, including their name, address, phone, and email, so I can contact them for interviews.

Back-End Development Tasks

Define relational SQL query to perform a JOIN between profiles and final_applications tables. (2 days) - 100% Complete

Create GET endpoint /api/jobs/{job_id}/applicants to fetch associated candidate data. (3 days) - 100% Complete

Implement ApplicantResponse Pydantic model to ensure clean data serialization. (1 day) - 100% Complete

Test endpoint with Postman to verify 200 OK status and correct data mapping. (1 day) - 100% Complete

User Story #10 - Secure Application Handshake
As a system administrator, I want to ensure that applying for a job requires a valid API key and checks for data integrity, so that the database remains secure and consistent.

Back-End Development Tasks

Create verify_api_key dependency to validate X-API-Key within the request headers. (2 days) - 100% Complete

Configure 422 Unprocessable Entity error for missing headers and 401 for invalid keys to meet documentation standards. (2 days) - 100% Complete

Implement database integrity checks to verify job_id and user_email exist before insertion. (2 days) - 100% Complete

Apply SQL UNIQUE constraints to prevent a single user from applying to the same job multiple times. (1 day) - 100% Complete

Current Status & Issues
Current Status: All backend endpoints for this iteration are functional and have been tested for both "Happy Path" (200 OK) and "Security/Error Path" (401/422).

Issues Encountered:

Port Visibility: Faced a 401 issue due to GitHub Codespaces port security; resolved by setting Port 8000 to "Public."

Filter Mapping: Adjusted Story #9 filters from "keyword" to "category" based on professor feedback to ensure 100% rubric compliance.

Validation: Manually triggered 422 errors for missing headers to satisfy acceptance criteria.
