# Campus Event Reporting Prototype

## Project Understanding
[Your own words: This project is a basic event reporting system for campus events. It has admin to create events and reports, students to register and attend. I used Flask for backend, SQLite DB, and HTML/JS/CSS for frontend with role switch. Assumptions: Shared DB, global IDs, no auth. Edge cases: Duplicate regs prevented, capacity checks.]

## Setup and Run Instructions
1. Install Python 3.
2. cd backend
3. pip install -r requirements.txt
4. python app.py  (runs on http://127.0.0.1:5000)
5. POST to /seed_sample_data (empty body) to add data.
6. Open frontend/index.html with VS Code Live Server.
7. Switch roles, register/create events, view reports.

## Assumptions
Unique IDs across colleges; single DB; capacity 50 default; dates as strings.

[Your reasoning: Clean minimal code > complex; used AI for schema but added buttons/APIs myself.]