VP := env("VP", "vp")

set shell := ["bash", "-euo", "pipefail", "-c"]
set script-interpreter := ["bash"]

# Run the full gate. Only a stable, fully staged tree can be reused by tbd.
[group('gate')]
[script]
check:
    set -euo pipefail
    record=$(git rev-parse --git-path advena-check) || exec just _full-check
    : > "$record"
    before=$(just _check-input) || before=''
    just _full-check
    if [[ -n "$before" ]] && after=$(just _check-input) && [[ "$before" == "$after" ]]; then
        printf '%s\n' "$after" > "$record"
    fi

_full-check: check-fast mutation-sweep glossary::check test-submission

# A single TSV row of base and tree IDs, or no row when the inputs are uncertain.
[script]
_check-input:
    set -euo pipefail
    git diff --quiet -- || exit 0
    others=$(git ls-files --others --exclude-standard)
    [[ -z "$others" ]] || exit 0
    base=$(git rev-parse --verify --quiet refs/remotes/origin/main) || exit 0
    tree=$(git write-tree)
    printf '%s\t%s\n' "$base" "$tree"

# Reuse just check before submission only for the exact tree and base it checked.
[group('gate')]
[script]
tbd-local:
    set -euo pipefail
    if record=$(git rev-parse --git-path advena-check) && [[ -s "$record" ]] &&
       input=$(just _check-input) && [[ -n "$input" ]] && previous=$(cat "$record") && [[ "$previous" == "$input" ]]; then
        echo "just check passed for this tree and base"
        exit 0
    fi
    exec just check

# Exercise check and tbd build local in disposable Git repositories.
[group('test')]
test-submission:
    go test tests/submission_test.go

# Everything but the mutation sweep, the proofs and the model checks, which take minutes.
check-fast: check-test-types lint-workflows frontend-install backend-install frontend-format backend-format frontend-test backend-test glossary::anchor-check core-shell-gate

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
    cd backend/genai && uv run --frozen --python 3.14 ruff check
    cd backend/genai && uv run --frozen --python 3.14 ruff format --check

frontend-test:
    cd frontend/web && bun run test

backend-test:
    cd backend/genai && CI=true GOOGLE_CLOUD_PROJECT=test-project uv run --frozen --python 3.14 pytest --log-cli-level=INFO

# The commit of github.com/hironow/skills that both gate tools are built from
skills_commit := "88cb7a9d759d3bc70497332293c254f6fcb4c66a"

# src/domain stays pure, and each decision left in the shell has its reason in shell-decisions.txt.
# A module outside these paths is not checked: add its -shell when src.main starts to import it.
# The core may import zoneinfo: it only reads the fixed table of time zones.
# The tool does not see datetime.today(), date.today() and datetime.utcnow() in the core: look for them in review.
core-shell-gate:
    #!/usr/bin/env bash
    set -euo pipefail
    anchors="$(mktemp)"
    trap 'rm -f "$anchors"' EXIT
    (cd glossary && lake exe claims anchors) > "$anchors"
    cd backend/genai
    go run github.com/hironow/skills/core-shell-gate/assets/core-shell-gate@{{skills_commit}} \
      -lang python -module . -core src/domain \
      -shell src/main.py -shell src/event_sourcing/workflows.py -shell src/event_sourcing/entity \
      -shell src/blob -shell src/database -shell src/book/feed.py -shell src/book/oai_pmh.py \
      -shell src/llm -shell src/tts -shell src/logger -shell src/utils.py \
      -allow-import collections.abc -allow-import datetime -allow-import pydantic \
      -allow-import re -allow-import urllib.parse -allow-import zoneinfo \
      -glossary-anchors "$anchors" -decisions shell-decisions.txt
    # The frontend: who may sign in, and which page opens. The tool follows a relative import, not an `@/` one.
    cd ../../frontend/web
    go run github.com/hironow/skills/core-shell-gate/assets/core-shell-gate@{{skills_commit}} \
      -lang ts -module . -core lib/domain -shell auth.ts -shell auth.config.ts -shell middleware.ts \
      -decisions shell-decisions.txt

# A test in tests/domain notices each flipped decision of the core (src/domain, and lib/domain of the frontend); mutation-survivors.txt says why the rest cannot be noticed.
mutation-sweep:
    cd backend/genai && CI=true GOOGLE_CLOUD_PROJECT=test-project \
      go run github.com/hironow/skills/mutation-sweep/assets/mutation-sweep@{{skills_commit}} \
      -lang python -uv "$(command -v uv)" -module . -package src/domain -tests tests/domain \
      -survivors mutation-survivors.txt -workers "$(( ({{num_cpus()}} + 1) / 2 ))"
    cd frontend/web && go run github.com/hironow/skills/mutation-sweep/assets/mutation-sweep@{{skills_commit}} \
      -lang ts -bun "$(command -v bun)" -module . -package ./lib/domain -tests ./tests/domain \
      -survivors mutation-survivors.txt -workers "$(( ({{num_cpus()}} + 1) / 2 ))"

# Install the generator used by check-generated and CI.
install-json2ts:
    bun install -g --minimum-release-age 604800 json-schema-to-typescript@16.0.0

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
