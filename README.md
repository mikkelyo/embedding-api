# embedding-api

[![CI](https://github.com/mikkelyo/embedding-api/actions/workflows/ci.yml/badge.svg)](https://github.com/mikkelyo/embedding-api/actions/workflows/ci.yml)

An HTTP API that serves the
[multilingual-e5-large](https://huggingface.co/intfloat/multilingual-e5-large)
embedding model from Microsoft. Send it texts in any of ~100 languages and it returns
one 1024-dimensional, unit-length vector per text. It runs on CPU.

## Run it

You need [uv](https://docs.astral.sh/uv/). The first start downloads the model
(~2.2 GB) into the Hugging Face cache; after that, startup takes a few seconds.

```bash
cp .env.example .env    # sets SERVICE_API_KEY, the token callers must send
uv run python api.py    # installs dependencies, serves http://127.0.0.1:8080
```

Or with Docker. The image has the model baked in, so containers start without
downloading anything. CI builds it on every push and checks that the container serves
embeddings:

```bash
docker build -t embedding-api .
docker run -p 8080:8080 -e SERVICE_API_KEY=local-dev-token embedding-api
```

Then open the Swagger docs at <http://127.0.0.1:8080/apidocs>: click **Authorize**,
paste the token, and try `POST /v1/embed`. Or use curl:

```bash
curl -X POST http://127.0.0.1:8080/v1/embed \
  -H "Authorization: Bearer local-dev-token" -H "Content-Type: application/json" \
  -d '{"Texts": ["Hvad er hovedstaden i Danmark?"], "InputType": "query"}'
```

```json
{"Model": "intfloat/multilingual-e5-large", "Dimensions": 1024, "Embeddings": [[0.034, 0.025, ...]]}
```

## The API

| Route | Auth | Purpose |
|---|---|---|
| `POST /v1/embed` | bearer token | Embed 1–64 texts. |
| `GET /health/live` | none | The process is up. Does no work. |
| `GET /health/ready` | none | The model can embed a text right now. |
| `GET /apidocs` | none | Swagger UI. |

**Request.** `Texts` is a list of 1–64 non-blank strings, each at most 8192
characters. `InputType` is `query` (the default) for search queries or `passage` for
the documents being searched. E5 was trained to embed the two differently, so this
matters for retrieval quality; the API adds the `query: ` / `passage: ` prefix the
model expects. Texts longer than 512 tokens are truncated by the model.

**Errors.** Every failure, including ones nothing anticipated, returns the same body
with a stable `ErrorCode`, so clients and alerts can match on it:

```json
{"Type": "https://httpstatuses.com/400", "Title": "Bad Request", "Status": 400,
 "Detail": "The request payload is invalid.", "ErrorCode": "api/validation-error",
 "Errors": ["body.Texts: List should have at least 1 item after validation, not 0"]}
```

| Status | ErrorCode | When |
|---|---|---|
| 400 | `api/validation-error` | The body breaks a rule above. |
| 401 | `api/authentication-error` | Missing or wrong bearer token. |
| 500 | `api/embedding-error` | The model failed; the traceback goes to the log. |
| 500 | `api/error` | Anything else unexpected. |

**Logging.** Every request gets an access-log line with its status, duration and an
`X-Request-Id` (echoed from the request, or generated and returned in the response
header). Each embed request also logs metrics: request count, text count and
inference duration.

Limits, model name and device (`cpu` / `cuda`) live in `settings.json`. Secrets come
from the environment, `.env` or `.secrets.json` (both gitignored).

## Design

The code follows **ports and adapters**: the business logic depends on interfaces
(ports), and everything that touches a library or the outside world sits behind an
adapter. Swapping the model, or adding a second one, means writing a new adapter;
the rest of the code doesn't change.

```
embedding_api/
├── domain/           pure data and rules: InputType, EmbeddingResult, exceptions
├── application/      use cases (EmbeddingService, HealthService) and ports
│   └── ports/        EmbeddingPort, MetricsPort: typing.Protocol interfaces
├── infrastructure/   adapters: the only code that imports sentence-transformers
│   ├── embedding/    E5EmbeddingAdapter
│   └── observability/LoggingMetricsAdapter
├── presentation/     FastAPI routes, request/response models, auth, error handlers
└── di_container.py   wires adapters into use cases; the only module that sees all layers
```

One embed request, end to end:

```
POST /v1/embed
  -> require_api_key                bearer token checked
  -> EmbedRequestModel              Pydantic validates limits, strips whitespace
  -> EmbeddingService.embed()       records metrics, logs
  -> EmbeddingPort
  -> E5EmbeddingAdapter             adds the E5 prefix, runs the model in a worker
                                    thread, normalises, turns errors into EmbeddingException
  -> EmbedResponseModel             serialised as PascalCase JSON
```

Choices worth knowing about:

- **The model loads once, at startup**, so no request pays for loading it.
- **Inference runs in a worker thread** (`asyncio.to_thread`). It is CPU-bound and
  would otherwise block the event loop, stalling every other request, including
  health checks.
- **Vectors are normalised**, so cosine similarity is a plain dot product.
- **Readiness does real work**: `/health/ready` embeds a tiny text, so it catches a
  model that loaded but fails, not just a process that is up.
- **CPU-only torch** is pinned in `pyproject.toml`, which keeps the image free of
  gigabytes of unused CUDA libraries.

## Develop

```bash
uv sync --extra dev    # adds pytest, ruff, black and mypy
uv run pytest          # fast unit tests; the model is replaced by a stub
uv run pytest -m slow  # one end-to-end test against the real model
uv run ruff check .    # lint
uv run black .         # format
uv run mypy .          # type check
```

The slow test checks that a Danish query lands closer to the right English passage
than to an unrelated one, which proves the multilingual retrieval actually works.
