# CLAUDE.md

## Project
HTTP API serving the `intfloat/multilingual-e5-large` embedding model, built for a
job-assignment presentation. Uses `uv` for dependency management.

## Stack
- Python 3.12+
- FastAPI + uvicorn for the HTTP edge
- Pydantic v2 for validation, DTOs and config models
- dynaconf for layered settings
- dependency-injector for DI
- pytest for tests

## Architecture
Ports and adapters. `presentation -> application -> domain`, and
`infrastructure -> application.ports + domain`.

- `domain/` is pure: stdlib and Pydantic only.
- `application/` holds use cases and `Protocol` ports; it never imports
  `infrastructure`, `presentation` or a vendor SDK.
- `infrastructure/` holds every vendor SDK and all I/O, and converts vendor types and
  vendor exceptions to domain ones at the boundary.
- `presentation/` holds FastAPI, DTOs and auth, and reaches use cases through the container.
- `di_container.py` is the only module allowed to import from every layer.

Adapters satisfy ports structurally — never subclass a port; assert
`isinstance(adapter, SomePort)` in tests instead. Every new provider needs a case in
`tests/unit/test_di_container.py`. See README.md for the layer map and request flow,
and the end of this file for the steps for adding a port, adapter and use case.

Docstrings are one line. Signatures are typed, so never restate parameters, returns
or attributes in prose — use a `#` comment where the *reason* is not obvious.

## Commands
`uv` is used for all tooling — running scripts, tests, linters, and formatters.

```bash
uv run pytest          # run tests
uv run ruff check .    # lint
uv run black .         # format
uv run mypy .          # type check
```

## Conventions

### 1. Keep It Simple
- Line length: 88 (black/ruff)
- Write straightforward, readable code that solves the problem at hand.
- Prefer clarity over cleverness. If a simple solution works, use it. THIS IS IMPORTANT.
- Handle edge cases gracefully, but don't add complexity for hypothetical scenarios.
- Only introduce patterns or structures when they provide clear benefits.
- Leave the code better and more simple than you found it.
- Don't add comments unless the logic isn't self-evident.
- *No defensive coding.* Don't add `if x is None` fallbacks, `Optional` wrappers, or lazy-import defaults to "be safe". If something is required, make it required and let it fail clearly.
- *No redundant fallback logic.* If a value is already set earlier in a function, don't add fallback code to set it again in an `except` block. Trust the existing code flow.
- *No wrapping DI-provided dependencies.* Services from the DI container are always available. Don't add `try/except` or `None` checks around `container.infrastructure.x()` calls — if infrastructure is broken, the app should fail clearly at startup.
- Don't change docstrings or comments unless directly relevant for the change you are working on.
- *Don't ever commit to main* — let the user merge the PR.

### 2. Document Inline
- Keep documentation close to the code it describes — makes it easy to follow and maintain.

### 3. Verify Changes Carefully
- Read through all changes carefully before considering the task complete.
- Review the associated parts of the codebase that your changes touch or depend on.
- Ensure no functionality is broken and the implementation works correctly.

### 4. Use Subagents for Complex Evaluations
- When a change touches multiple systems or has non-obvious side effects, spawn a subagent to evaluate the changes.
- Give the subagent clear instructions on what to check and what context to review.
- Create multiple subagents for different aspects of the change if needed (e.g., one for logic review, one for integration points).
- Wait for subagent findings before finalizing.

### 5. Async-Safe External Calls
- External API calls (HTTP, database, etc.) used during async tool/agent execution must not block the event loop.
- Either use async libraries, or wrap sync calls with `asyncio.to_thread()`.
- Pre-load/cache data at startup where possible.
- Blocking calls inside `asyncio.gather()` will serialize execution and cause severe delays.

## Adding a port, adapter and use case

1. **Port** — `application/ports/<name>_port.py`: `from __future__ import annotations`,
   a `@runtime_checkable class <Name>Port(Protocol)` whose docstring says what the port
   *hides*, and keyword-only methods with `...` bodies.
2. **Config** — a Pydantic model, every field with a default, validation bounds and a
   `description=`, in `infrastructure/configurations/<system>_config.py`. Add it to
   `Settings` in `config.py` and give it a block in `settings.json`. Use
   `EnvNameString` for names that must be scoped per environment.
3. **Adapter** — `infrastructure/<vendor>/<name>_adapter.py`: a plain class with a
   keyword-only constructor whose docstring names the port it implements. Do not
   subclass the port. Translate vendor types *and* vendor exceptions at the boundary.
4. **Use case** — `application/<thing>_service.py`: keyword-only constructor, every
   collaborator injected and typed by its port, raising domain exceptions only.
5. **Wiring** — in `di_container.py`, add the adapter to `InfrastructureContainer`
   (`Singleton` for process-wide state, `Factory` for per-request objects) and the use
   case to `ServiceContainer`.
6. **Endpoint** — add `presentation/api/v1/<feature>_endpoints.py`, resolve the use case
   inside the handler body with `container.services.<x>()`, apply
   `responses=ERROR_RESPONSES` and `dependencies=AUTH`, and include the router from
   `presentation/api/v1/__init__.py`.
7. **Tests** — one module per adapter and use case in `tests/unit/`, every collaborator a
   `MagicMock()`, and a case in `tests/unit/test_di_container.py` that resolves the new
   provider and asserts it satisfies its port. That file is the only guard against
   silent wiring drift.

## Conventions

- A one-line docstring on every module, class and public function. Signatures are
  typed, so do not restate parameters and return values in prose; use a `#` comment
  where the *reason* for the code is not obvious.
- Keyword-only constructors and keyword-only public method parameters.
- DTOs use `ConfigDict(validate_by_name=True)` with PascalCase `alias=`, so the wire
  contract is PascalCase while Python stays snake_case.
- User-facing strings live in `constants/static_messages.py`.
- File names state the role: `*_port.py`, `*_service.py`, `*_adapter.py`,
  `*_config.py`, `*_endpoints.py`, `*_request_model.py`, `*_response_model.py`.
