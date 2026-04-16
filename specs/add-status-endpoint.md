# Feature: Add /status Endpoint

## Feature Description
Add a `GET /status` endpoint to the FastAPI server that returns a lightweight JSON payload containing the server version, uptime in seconds since the server started, and the current timestamp in ISO 8601 format. This gives operators and monitoring tools a dedicated, opinionated status check separate from the richer `/api/health` endpoint.

## User Story
As a DevOps engineer or monitoring tool
I want to call `GET /status` and receive server version, uptime, and current timestamp
So that I can quickly verify the server is running and how long it has been up without triggering database operations

## Problem Statement
The existing `/api/health` endpoint performs a live SQLite query to count tables, making it heavier than necessary for simple liveness/uptime checks. There is no dedicated, lightweight endpoint that exposes the server's version string and a wall-clock uptime counter in a single predictable response.

## Solution Statement
Introduce a new `GET /status` endpoint that reads the already-captured `app_start_time` module-level variable and returns three fields: a hardcoded version string (`'1.0.0'`), uptime in seconds (float), and the current UTC timestamp in ISO 8601 format. A new `StatusResponse` Pydantic model will follow the existing conventions in `core/data_models.py`. A dedicated test file will cover the endpoint using FastAPI's `TestClient`.

## Relevant Files
Use these files to implement the feature:

- `app/server/core/data_models.py` — home for all Pydantic request/response models; add `StatusResponse` here following existing conventions
- `app/server/server.py` — FastAPI application file; register the new `GET /status` route and reuse `app_start_time` (already defined on line 67)

### New Files
- `app/server/tests/test_server.py` — new test module for FastAPI endpoint-level tests using `TestClient`; tests the `/status` response shape, status code, and field semantics

## Implementation Plan
### Phase 1: Foundation
Define the `StatusResponse` Pydantic model in `core/data_models.py` so it is available to both the server and tests.

### Phase 2: Core Implementation
Register the `GET /status` route in `server.py`, reusing the existing `app_start_time` variable and the `datetime` import already present in the file.

### Phase 3: Integration
Write endpoint-level tests using `TestClient` that verify the HTTP status code, response shape, and field semantics. Run the full test suite to confirm zero regressions.

## Step by Step Tasks

### Step 1: Add StatusResponse model to data_models.py
- Open `app/server/core/data_models.py`
- Add a new `StatusResponse` Pydantic model after the `HealthCheckResponse` class:
  ```python
  class StatusResponse(BaseModel):
      version: str
      uptime_seconds: float
      timestamp: str  # ISO 8601 format
  ```
- Import is already covered by existing imports (`BaseModel`, `Optional` etc.)

### Step 2: Register GET /status endpoint in server.py
- Open `app/server/server.py`
- Add `StatusResponse` to the import from `core.data_models`
- Add the endpoint function after the existing `health_check` function:
  ```python
  @app.get("/status", response_model=StatusResponse)
  async def status() -> StatusResponse:
      """Lightweight status endpoint returning version, uptime, and current timestamp"""
      uptime = (datetime.now() - app_start_time).total_seconds()
      response = StatusResponse(
          version="1.0.0",
          uptime_seconds=uptime,
          timestamp=datetime.now().isoformat()
      )
      logger.info(f"[SUCCESS] Status check: version={response.version}, uptime={uptime:.2f}s")
      return response
  ```

### Step 3: Create tests/test_server.py with endpoint tests
- Create `app/server/tests/test_server.py`
- Use FastAPI's `TestClient` to test the `/status` endpoint:
  - Test HTTP 200 status code
  - Test response contains `version`, `uptime_seconds`, and `timestamp` keys
  - Test `version` equals `"1.0.0"`
  - Test `uptime_seconds` is a non-negative float
  - Test `timestamp` is a valid ISO 8601 string (parseable by `datetime.fromisoformat`)

### Step 4: Run validation commands
- Run `cd app/server && uv run pytest` to confirm all tests pass with zero regressions

## Testing Strategy
### Unit Tests
- No pure unit tests needed for this endpoint — all logic is a single arithmetic expression against module state; endpoint-level tests provide sufficient coverage.

### Integration Tests
- `TestClient` tests in `tests/test_server.py` act as integration tests for the full request/response cycle:
  - `GET /status` returns HTTP 200
  - Response JSON has exactly the fields `version`, `uptime_seconds`, `timestamp`
  - `version` is `"1.0.0"`
  - `uptime_seconds` is `>= 0`
  - `timestamp` is parseable as ISO 8601

### Edge Cases
- `uptime_seconds` should be `0.0` or very small when measured immediately after server start (not negative)
- `timestamp` must be a valid ISO 8601 string regardless of locale or system timezone

## Acceptance Criteria
- `GET /status` returns HTTP 200
- Response body is valid JSON with keys: `version`, `uptime_seconds`, `timestamp`
- `version` is always `"1.0.0"`
- `uptime_seconds` is a non-negative float reflecting time since server start
- `timestamp` is the current server time in ISO 8601 format (e.g. `"2026-04-16T10:05:33.123456"`)
- All existing tests continue to pass

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest` - Run server tests to validate the feature works with zero regressions
- `cd app/server && uv run pytest tests/test_server.py -v` - Run only the new endpoint tests with verbose output
- `cd app/server && uv run python -c "from fastapi.testclient import TestClient; from server import app; c = TestClient(app); r = c.get('/status'); print(r.status_code, r.json())"` - Quick smoke test of the /status endpoint

## Notes
- The `app_start_time` variable is already defined at module level in `server.py` (line 67) — no new module state is needed.
- `datetime.now().isoformat()` produces a local-time ISO 8601 string consistent with how other timestamps are generated in the server (e.g. `InsightsResponse.generated_at`).
- The route is registered as `/status` (not `/api/status`) to keep it at the root level, matching common convention for infrastructure/liveness endpoints. Adjust if the team prefers `/api/status`.
- No new packages are required.
