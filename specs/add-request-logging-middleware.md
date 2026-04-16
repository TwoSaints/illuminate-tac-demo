# Feature: Add Request Logging Middleware

## Feature Description
Add a lightweight HTTP middleware to `app/server/server.py` that automatically logs every incoming request with the request timestamp (ISO 8601), HTTP method, URL path, and response time in milliseconds. This gives developers and operators instant visibility into server traffic without instrumenting each endpoint individually.

## User Story
As a developer or operator
I want every HTTP request handled by the server to be automatically logged with timestamp, method, path, and response time
So that I can monitor traffic, debug issues, and profile endpoint performance without modifying individual route handlers

## Problem Statement
Currently the server logs success/error outcomes inside each individual route handler (e.g., `[SUCCESS] File upload: ...`, `[ERROR] Query processing failed: ...`). There is no unified, automatic record of every incoming request and its response time. Adding per-route logging is repetitive and error-prone; new endpoints can silently omit it. Operators have no single log stream to observe all traffic.

## Solution Statement
Register a single FastAPI HTTP middleware using the `@app.middleware("http")` decorator. The middleware records the request timestamp before calling the next handler, awaits the response, computes the elapsed time in milliseconds, and emits one `logger.info` line per request. No new packages are required — FastAPI's `Request` object and the existing `logger`/`datetime` are sufficient.

## Relevant Files
Use these files to implement the feature:

- `app/server/server.py` — The FastAPI application file where the middleware will be registered. The `logger`, `datetime`, and `app` instance are already defined here. `Request` needs to be added to the `fastapi` import on line 1.

### New Files
- `app/server/tests/test_server.py` — New test module for FastAPI endpoint-level tests using `TestClient`; tests that the middleware logs requests and that existing endpoints are unaffected.

## Implementation Plan
### Phase 1: Foundation
Update the `fastapi` import in `server.py` to include `Request`, which is required for the middleware callable signature.

### Phase 2: Core Implementation
Register the `@app.middleware("http")` function immediately after the CORS middleware setup block. The middleware captures `datetime.now()` before calling `call_next`, awaits the response, computes elapsed milliseconds, and logs one `INFO` line per request.

### Phase 3: Integration
Create `tests/test_server.py` using FastAPI's `TestClient`. Verify that the middleware does not alter HTTP responses, that the log output contains the expected fields, and that all existing tests continue to pass.

## Step by Step Tasks

### Step 1: Add `Request` to the fastapi import in server.py
- Open `app/server/server.py`
- Update line 1 from:
  ```python
  from fastapi import FastAPI, File, UploadFile, HTTPException
  ```
  to:
  ```python
  from fastapi import FastAPI, File, UploadFile, HTTPException, Request
  ```

### Step 2: Register the request logging middleware in server.py
- In `app/server/server.py`, add the middleware function directly after the CORS `app.add_middleware(...)` block (around line 65) and before the `app_start_time` variable:
  ```python
  @app.middleware("http")
  async def log_requests(request: Request, call_next):
      start_time = datetime.now()
      response = await call_next(request)
      response_time_ms = (datetime.now() - start_time).total_seconds() * 1000
      logger.info(
          f"[REQUEST] {start_time.isoformat()} {request.method} {request.url.path} {response_time_ms:.2f}ms"
      )
      return response
  ```
- The middleware:
  - Captures `start_time` before delegating to the next handler so the timestamp reflects when the request arrived
  - Calls `call_next(request)` to get the real response (does not swallow exceptions or alter status codes)
  - Computes `response_time_ms` after the response is produced
  - Logs with the `[REQUEST]` prefix to distinguish from per-endpoint `[SUCCESS]`/`[ERROR]` lines
  - Returns the unmodified response

### Step 3: Create tests/test_server.py with middleware tests
- Create `app/server/tests/test_server.py`
- Import `TestClient` from `fastapi.testclient` and `app` from `server`
- Import `logging` and use `caplog` (pytest fixture) to capture log output
- Write the following tests:
  - `test_middleware_does_not_alter_health_response` — GET `/api/health` still returns HTTP 200 and a valid JSON body after middleware is in place
  - `test_middleware_logs_method_and_path` — assert the captured log contains `GET` and `/api/health`
  - `test_middleware_logs_timestamp` — assert the log line contains an ISO 8601-style timestamp substring (e.g. matches `\d{4}-\d{2}-\d{2}T`)
  - `test_middleware_logs_response_time_ms` — assert the log line contains a float followed by `ms`
  - `test_middleware_logs_post_request` — POST `/api/query` (with a minimal JSON body) logs `POST` and `/api/query`

### Step 4: Run validation commands
- Run the full test suite: `cd app/server && uv run pytest`
- Run the new server tests verbosely: `cd app/server && uv run pytest tests/test_server.py -v`

## Testing Strategy
### Unit Tests
No isolated unit tests are needed for the middleware itself — the logic is a single arithmetic expression and a logger call; `TestClient` integration tests provide sufficient coverage at lower cost.

### Integration Tests
`TestClient` tests in `tests/test_server.py` exercise the full middleware-to-route pipeline:
- Verify existing endpoints still return correct HTTP status codes and response shapes
- Capture log output via `caplog` to assert that the `[REQUEST]` log line contains all required fields (timestamp, method, path, response time)

### Edge Cases
- `response_time_ms` must be `>= 0` (never negative)
- Middleware must not swallow exceptions raised by route handlers — if a handler raises `HTTPException`, the middleware should still log the request and propagate the response normally
- Paths with URL parameters (e.g., `/api/table/my_table`) must log the literal path, not a template (e.g., `/api/table/my_table`)

## Acceptance Criteria
- Every HTTP request to any endpoint produces exactly one `[REQUEST]` log line at `INFO` level
- Each log line contains: ISO 8601 timestamp, HTTP method, URL path, and response time in milliseconds (format: `{float}ms`)
- Middleware does not modify HTTP status codes or response bodies
- No new packages are required
- All existing tests continue to pass with zero regressions

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest` - Run the full server test suite with zero regressions
- `cd app/server && uv run pytest tests/test_server.py -v` - Run only the new middleware tests verbosely
- `cd app/server && uv run python -c "import logging; logging.basicConfig(level=logging.INFO); from fastapi.testclient import TestClient; from server import app; c = TestClient(app); r = c.get('/api/health'); print('Status:', r.status_code)"` - Quick smoke test confirming the health endpoint still works through the middleware

## Notes
- The `@app.middleware("http")` decorator is the idiomatic FastAPI/Starlette approach and requires no new packages — `Request` is already part of `fastapi`.
- Placement matters: the middleware decorator should be registered before route definitions so it wraps all routes uniformly.
- The `[REQUEST]` prefix distinguishes middleware-level traffic logs from the per-endpoint `[SUCCESS]`/`[ERROR]` lines already present, making log parsing straightforward.
- `request.url.path` returns only the path segment (e.g., `/api/health`), not the full URL with host/scheme — this is the appropriate granularity for access logs.
- `start_time` is captured before `call_next` so the timestamp reflects when the request was received, not when the response was sent.
- No new packages are required.
