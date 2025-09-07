# Design Document

## Data to Track
- Events: Added capacity (int, default 50).
- ...

## Database Schema
Events: ... , capacity INTEGER DEFAULT 50

## API Design (New/Updated)
- GET /students: List all students.
- GET /events: Now includes reg_count.
- GET /registrations/<event_id>: List registered students.
- PUT /update_event: Update event (body: {id, name, ...})
- GET /total_events: Count events.
- GET /total_registrations_all: Sum registrations.
- GET /average_attendance_all: Avg % across events.
- GET /upcoming_events: Count future events (based on date > '2025-09-07').

## Workflows
- Student registers: API call, refresh UI.
- Admin creates/updates: Form submit, refresh lists.
- View registrations: Load dynamic list, add registration form.

## Assumptions & Edge Cases
- Student ID selected from dropdown for "any student".
- Dates compared as strings; for real, use datetime.
- No auth; demo only.
- Capacity for progress (reg_count / capacity * 100).
- Edge: Max registrations = capacity (add check in register).