Python Backend Engineer – Take Home Assessment
AI-Powered Task Management REST API
Overview

This project is a REST API built using FastAPI and PostgreSQL that acts as a bridge between a local database and an external AI service. The application allows users to manage tasks while automatically generating summaries for task descriptions using an external LLM (Gemini API).

Tech Stack

Python 3.10+

FastAPI

PostgreSQL

SQLAlchemy / SQLModel

Pydantic

Gemini API (External AI)

Pytest, HTTPX

API Endpoints
Method	Endpoint	Description
POST	/tasks	Create a task with AI-generated summary
GET	/tasks/{id}	Retrieve a task
PUT	/tasks/{id}	Update a task
DELETE	/tasks/{id}	Delete a task
Problem Understanding & Assumptions

The service maintains state in PostgreSQL and integrates with an external API to enrich stored data. Task summaries are generated automatically and regenerated only when descriptions change. Authentication and rate limiting are considered out of scope.

Design Decisions

Layered architecture for maintainability

Strict request and response validation using Pydantic

External API calls handled asynchronously with timeouts

Graceful handling of external API failures

Solution Approach

Requests are validated, processed through business logic, enriched using the external AI service, and persisted in the database. All endpoints interact with the database and return appropriate HTTP status codes.

Error Handling

Validation errors return 422

Missing resources return 404

External API failures return 503

Unexpected errors return 500

Global exception handlers are used for consistency.

Testing

The project includes unit and integration tests using Pytest and HTTPX. External API calls are mocked to ensure deterministic and reliable test execution. All CRUD operations and failure scenarios are covered.

How to Run
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload


API documentation is available at /docs.

Conclusion

This project demonstrates clean backend design, external API integration, strict validation, reliable error handling, and comprehensive testing in alignment with the assessment requirements.