FROM ghcr.io/astral-sh/uv:0.13.12@sha256:9a080616fc96583cc7014041433121eec66b0e00d255a25b4d9ba81397716fbb AS uv
FROM python:3.11.9-slim-bookworm@sha256:8fb099199b9f2d70342674bd9dbccd3ed03a258f26bbd1d556822c6dfc60c317 AS base
WORKDIR /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev --no-install-project --python /usr/local/bin/python
COPY README.md ./
COPY src/ src/
RUN uv sync --locked --no-dev --no-editable

FROM base
COPY --from=build /app/.venv .venv/
COPY config/ config/
COPY data/examples/ data/examples/
COPY data/semantic/ data/semantic/
COPY data/release/ data/release/
COPY results/phase3/ results/phase3/
COPY results/phase4/ results/phase4/
COPY results/phase5/ results/phase5/
COPY results/phase6/ results/phase6/
COPY results/phase7/verification.json results/phase7/
COPY results/phase7a/verification.json results/phase7a/
COPY results/phase7b/verification.json results/phase7b/
COPY results/phase7c/ results/phase7c/
COPY scripts/sample.py scripts/sample.py
RUN install -d -o 10001 -g 10001 output output/samples data/generated
USER 10001:10001
CMD ["python", "scripts/sample.py"]
