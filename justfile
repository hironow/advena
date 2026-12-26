VP := env("VP", "vp")

set shell := ["bash", "-euo", "pipefail", "-c"]

check: check-fast glossary::check

# Everything but the proofs and the model checks, which take minutes. `tbd land` runs it before each push.
check-fast: check-test-types lint-workflows frontend-install backend-install frontend-format backend-format frontend-test backend-test glossary::anchor-check

# Seconds that each job of a workflow waited and ran, at p50 and p95: `just ci-times tbd-queue.yaml`
ci-times workflow runs="150":
    gh run list --workflow {{workflow}} --limit {{runs}} --json databaseId --jq '.[].databaseId' \
      | xargs -P 8 -I '{}' gh api 'repos/{owner}/{repo}/actions/runs/{}/jobs?filter=all' --jq '.jobs[] | select(.conclusion == "success" or .conclusion == "failure")' \
      | jq -rs 'def at(p): sort | .[((length * p) | ceil) - 1]; def secs(a; b): (b | fromdate) - (a | fromdate); group_by(.name)[] | [.[0].name, "runs", length, "wait", (map(secs(.created_at; .started_at)) | at(0.5), at(0.95)), "run", (map(secs(.started_at; .completed_at)) | at(0.5), at(0.95))] | @tsv'

lint-workflows:
    actionlint .github/workflows/*.yaml

frontend-install:
    cd frontend/web && bun install --frozen-lockfile

backend-install:
    cd backend/genai && uv sync --frozen --python 3.14

frontend-format:
    cd frontend/web && {{VP}} fmt --check

backend-format:
    cd backend/genai && uv run --frozen --python 3.14 ruff check --select I
    cd backend/genai && uv run --frozen --python 3.14 ruff format --check

frontend-test:
    cd frontend/web && bun run test

backend-test:
    cd backend/genai && CI=true GOOGLE_CLOUD_PROJECT=test-project uv run --frozen --python 3.14 pytest --log-cli-level=INFO

install-json2ts:
    bun install -g json-schema-to-typescript

check-generated:
    cd backend/genai && PYTHONPATH="$PWD" uv run --frozen --python 3.14 pydantic2ts --module src/event_sourcing/entity/user.py --output ../../frontend/web/lib/firestore/generated/entity_user.ts
    cd backend/genai && PYTHONPATH="$PWD" uv run --frozen --python 3.14 pydantic2ts --module src/event_sourcing/entity/radio_show.py --output ../../frontend/web/lib/firestore/generated/entity_radio_show.ts
    cd backend/genai && PYTHONPATH="$PWD" uv run --frozen --python 3.14 pydantic2ts --module src/event_sourcing/entity/user_keyword.py --output ../../frontend/web/lib/firestore/generated/entity_user_keyword.ts --exclude User --exclude UserId
    git diff --exit-code -- frontend/web/lib/firestore/generated

fix-format:
    cd frontend/web && {{VP}} fmt
    cd backend/genai && uv run --frozen --python 3.14 ruff check --select I --fix tests/conftest.py
    cd backend/genai && uv run --frozen --python 3.14 ruff format tests/conftest.py

check-test-types:
    cd backend/genai && uvx --exclude-newer-package ty=2026-10-12 --python 3.14 --from ty==0.0.86 ty check --python .venv/bin/python tests/conftest.py

install-actionlint:
    go install github.com/rhysd/actionlint/cmd/actionlint@v1.7.12
    if [ -n "${GITHUB_PATH:-}" ]; then printf '%s/bin\n' "$(go env GOPATH)" >> "$GITHUB_PATH"; fi

# Provable glossary: `just glossary check`, `just glossary generate`
mod glossary
