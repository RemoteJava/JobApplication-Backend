Project README: Release 1 (Backend)
Developer: Chloe Potter

Role: Backend Developer

1. Executive Summary
This release focuses on the core infrastructure of the job platform, including a cloud-hosted PostgreSQL database, a FastAPI backend, and secure API endpoints.

2. Development Log & Stand-up Adjustments
Note on Process Revision (May 12, 2026):
Following internal review and professor feedback regarding customer approval cycles, the focus for User Stories #7 and #10 was adjusted.

Action Taken: Reverted naming conventions and logic to align with the original Stand-up #1 documentation to ensure data integrity and architectural consistency.

Outcome: The backend is now fully synchronized with the agreed-upon release requirements.

3. Featured User Story: #8 (Profile Validation)
Customer Story: As a job seeker, I want to create a personal profile including my phone, address, and skills so employers can evaluate me.

Technical Implementation:

Developed POST /api/profiles with server-side validation.

Implemented Regex (Regular Expression) checks for valid email formats and minimum 7-digit phone numbers.

Integrated Pydantic models to ensure mandatory field compliance (Name, Email, Phone).

Acceptance Testing: * Verified 201 Created for valid data.

Verified 400 Bad Request with descriptive error messages for invalid emails/phones.

4. Technical Infrastructure
Database: PostgreSQL (Hosted on Render).

Aliasing Layer: Implemented a robust JSON mapping layer in the /api/jobs endpoint to ensure frontend compatibility across multiple naming conventions (e.g., jobCategory, category, job_title).

Security: Integrated API Key authentication (x-api-key) for protected administrative routes.

### **Change Management & Revision Log**

#### **Revision Note: May 12, 2026**
* **Target:** User Stories #7 and #10
* **Status:** Reverted/Adjusted to align with Stand-up #1 specifications.
* **Reason for Change:** Following the second stand-up meeting and professor feedback, it was determined that these stories were modified without formal customer approval. 
* **Resolution:** The backend logic and schema have been synchronized with the original project scope to ensure architectural alignment and fulfillment of the initial customer requirements.
