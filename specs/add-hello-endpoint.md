# Feature: Hello Endpoint

## Feature Description
Add a simple `GET /hello` endpoint to the FastAPI server that returns a static greeting payload. The endpoint serves as a lightweight sanity-check route that confirms the server is running and reachable without requiring database access or LLM calls.

## User Story
As a developer or API consumer
I want to call `GET /hello` and receive a predictable greeting response
So that I can quickly verify the server is up and responding correctly

## Problem Statement
The existing `/api/health` endpoint performs a database connection check, making it heavier than needed for a simple reachability ping. A dedicated `/hello` endpoint provides a zero-dependency confirmation that the application layer is alive.

## Solution Statement
Add a `HelloResponse` Pydantic model to `core/data_models.py` and register a `GET /hello` route in `server.py` that returns `{"message": "Hello from Illuminate AI!", "status": "ok"}`. The implementation follows the same conventions as every other endpoint in the file: typed response model, async handler, and a success log line.

## Relevant Files

- **`app/server/server.py`** - Register the new `GET /hello` route here, following the existing endpoint pattern (decorator, async handler, `response_model`, logger call).
- **`app/server/core/data_models.py`** - Add the `HelloResponse` Pydantic model alongside the other response models.
- **`app/server/tests/`** - Add a test file `tests/test_hello.py` that exercises the endpoint via FastAPI's `TestClient`.

### New Files
- **`app/server/tests/test_hello.py`** - Unit/integration test for the `/hello` endpoint using FastAPI `TestClient`.

## Implementation Plan
### Phase 1: Foundation
Define the `HelloResponse` Pydantic model in `data_models.py` so the endpoint has a typed return schema consistent with all other endpoints.

### Phase 2: Core Implementation
Register the `GET /hello` route in `server.py`, import the new model, and add the success log line.

### Phase 3: Integration
Write `tests/test_hello.py` to verify the endpoint returns the correct payload and HTTP 200, then run the full test suite to confirm no regressions.

## Step by Step Tasks

### Step 1: Add HelloResponse model to data_models.py
- Open `app/server/core/data_models.py`
- Add `HelloResponse` after `HealthCheckResponse`:
  ```python
  class HelloResponse(BaseModel):
      message: str
      status: str
  ```

### Step 2: Add the /hello endpoint to server.py
- Open `app/server/server.py`
- Import `HelloResponse` in the `from core.data_models import (...)` block
- Add the route after the health check endpoint and before the delete endpoint:
  ```python
  @app.get("/hello", response_model=HelloResponse)
  async def hello() -> HelloResponse:
      """Simple greeting endpoint"""
      response = HelloResponse(message="Hello from Illuminate AI!", status="ok")
      logger.info("[SUCCESS] Hello endpoint called")
      return response
  ```

### Step 3: Write tests in tests/test_hello.py
- Create `app/server/tests/test_hello.py`
- Use FastAPI `TestClient` to call `GET /hello`
- Assert HTTP 200, correct `message`, and correct `status`
- Include an edge-case test confirming the response schema is stable across repeated calls

### Step 4: Run validation commands
- Run the full test suite and confirm all tests pass with zero regressions

## Testing Strategy
### Unit Tests
- `GET /hello` returns HTTP 200
- Response body contains `{"message": "Hello from Illuminate AI!", "status": "ok"}`
- Response model fields `message` and `status` are both strings

### Integration Tests
- Endpoint is reachable through the FastAPI app instance (via `TestClient`)
- No side effects: database is not accessed, no external calls made

### Edge Cases
- Calling `/hello` multiple times returns the same deterministic response
- The route does not interfere with the existing `/api/health` endpoint

## Acceptance Criteria
- `GET /hello` responds with HTTP 200
- Response JSON is exactly `{"message": "Hello from Illuminate AI!", "status": "ok"}`
- All existing tests continue to pass
- New test file covers the endpoint with at least 2 assertions

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

```bash
cd app/server && uv run pytest tests/test_hello.py -v
```
```bash
cd app/server && uv run pytest -v
```

## Notes
- No new dependencies required; `pydantic` and `fastapi` are already in `pyproject.toml`.
- The route path is `/hello` (no `/api/` prefix) intentionally - it is a top-level convenience route, not part of the data API namespace. Adjust if project conventions require `/api/hello`.
- The endpoint is stateless and requires no authentication or database access, making it safe to call in any environment.
