FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /code
ENV PATH="/code/.venv/bin:$PATH" \
    HF_HOME=/models

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Bake the weights into the image so a container starts without a 2 GB download.
# This layer only rebuilds when the dependencies or the model change, not the code.
ARG MODEL_NAME=intfloat/multilingual-e5-large
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('${MODEL_NAME}')"
ENV HF_HUB_OFFLINE=1

COPY . .
RUN uv sync --frozen --no-dev

EXPOSE 8080

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]
