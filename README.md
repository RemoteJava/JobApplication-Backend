Stand Up Meeting: Release 2 Iteration 2 - Week 1
User Story #7 - Employer Applicant View
Story: An employer lists all job applicants for a job by right-clicking on a job and selecting "View Applicants." (Note: Per instructor feedback, the returned data includes the applicant's name, email address, and phone number.)

Back End Development Tasks

Relational Data Mapping – Define the SQL logic to join the profiles and final_applications tables based on user_email. (1.0 day) - 100% Complete

Endpoint Development – Create the GET /api/jobs/{job_id}/applicants web service in FastAPI. (0.5 days) - 100% Complete

Response Schema Design – Implement Pydantic models to ensure the applicant list includes name, email, and phone fields. (0.5 days) - 100% Complete

Data Retrieval Logic – Program the backend to execute the query and convert PostgreSQL results into a JSON array. (0.5 days) - 100% Complete

Success Response Implementation – Configure the API to return a 200 OK and the applicant list when data is found. (0.5 days) - 100% Complete

Failure Response Implementation – Implement error handling to return a 500 Internal Server Error if the database connection fails. (0.5 days) - 100% Complete

User Story #10 - Application Submission
Story: As a job seeker, I want to submit my application for a specific job, so that my interest and profile are shared with the hiring employer.

Back End Development Tasks

Application Payload Validation – Create a Pydantic model to validate the incoming job_id and user_email data. (0.5 days) - 100% Complete

Method 1 Security Implementation – Implement the verify_api_key dependency to authorize requests using the X-API-Key header. (1.0 day) - 100% Complete

Relational Integrity Check – Develop a backend verification step to ensure the job and profile exist before saving the application. (0.5 days) - 100% Complete

Duplicate Prevention Logic – Program a check for existing applications to prevent a user from applying for the same job twice. (0.5 days) - 100% Complete

POST Endpoint Development – Create the /api/applications web service to save data to the final_applications table. (0.5 days) - 100% Complete

Handshake Success Implementation – Configure the API to return a 201 Created status code upon a successful database write. (0.5 days) - 100% Complete
