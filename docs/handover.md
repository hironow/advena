# Handover

**Last updated:** 2026-12-26 14:40 (JST)
**Updated by:** Claude Code セッション 70d7e285-68a1-4c3c-bfec-574e8d5843bb

## Current State

TBD（`tbd` 0.1.0-rc.5、queue モード）を導入した（#224、commit `cfe2e88`）。
trunk は `main` の 1 本で、`develop` は無くなった。PR は無効で、変更は `git land` で入れる。
理由と影響は `docs/adr/0001-adopt-trunk-based-development.md` にある。
GitHub の ruleset 4 つは有効で、`tbd-trunk` と `tbd-audit` は success だった（2026-12-26）。
issue #4、#49、#75 は、2026-12-26 時点の判断で見送りとして閉じた。必要になれば reopen する。
backend の業務の判断のうち、値だけで決まるもの 5 つを `backend/genai/src/domain/` へ移した（#226）。動作は変えていない。
`frontend/` と `scripts/` は変えていない。
`docs/intent.md` はまだ無い。

## In Progress

core-shell-gate と mutation-sweep の導入（#226）。3 回に分けて入れる。

- 1 回目: `src/domain` への切り出し。手元で両方のツールを実行し、core の違反は 0、テストで捕まらない変異は等価な 4 件だけだった。
- 2 回目（未着手）: `justfile` の recipe、`shell-decisions.txt`（255 件に理由を付ける）、`mutation-survivors.txt`、CI の job。`justfile` と `.github/` に触るので、人の `/tbd approve` が要る。
- 3 回目（未着手）: mutation-sweep の CI での時間を 5 回測り、必須にするかを決める。

shell に残した業務の判断は #227 に一覧がある。

## Next Actions

1. 次の work unit の intent を持ち主が決め、`/intent-handover-governance` で `docs/intent.md` に書き取る。候補は「Known Risks」の用語集に関する 3 件。
2. intent が「1 日 2 本」の修正なら、まず失敗するテストを書く [Red]。
   - 場所: `backend/genai/tests/test_main.py`。
   - 内容: `/async_task`（kind=latest_all）を同じ日に 2 回呼ぶと、`radio_shows` に creating の文書が 2 つできることを示す。
   - 作法: CI=true では `db` が MockFirestore になる（`backend/genai/src/database/firestore.py:9`）。RSS、OAI-PMH、GCS の呼び出しは、既存のテストと同じく monkeypatch で置き換える。
   - 確認: `just backend-test` が赤になる。
   - 直し方の候補: `glossary/docs/production-policy.md` の条項 1。
3. 書影が表示されないかを画面で確かめる。
   - 手順: `mr f:emulator`、`mr be:dev`、`mr fe:dev` の順に起動し、本棚を開く。
   - 理由: NDL の書影 API は 2026-03-31 に終了している。URL を作っているのは `backend/genai/src/domain/ndl_search.py:33`。

## Known Risks / Blockers

- **「その日の本」が業務の言明と違う見込み。**
  - 待ち: 持ち主の判断（2026-11-14 から）。
  - 内容: 制作は RSS の `pubDate` で本を選ぶが、NDL の記録では発売日は `dcterms:issued` にあった。確かめたのは 2 件で、advena が使う `bib.xml` は未確認。
  - 緩和: 用語集の質問として残してある（`glossary/docs/generated/questions.md`）。
- **1 日 2 本の公開と、台本と音声の混線（モデル上の反例で、実装では未再現）。**
  - 緩和: Next Actions 2 でテストにする。手順は `glossary/docs/findings.md` の「限界」節。
- **書影が出ない見込み（画面では未確認）。**
  - 緩和: Next Actions 3。

- **脆弱性アラートが 4 件ある（orjson 3 件、うち critical 1 件。pillow 1 件）。**
  - 内容: 2026-12-26 の時点で、どれも修正版が出ていない。Dependabot は更新の PR を作らない。
  - 緩和: `gh api 'repos/hironow/advena/dependabot/alerts?state=open'` で見て、修正版が出たら `backend/genai/uv.lock` を更新する。
- **Build and Push は、新しい起動条件ではまだ動かしていない。**
  - 内容: 手動実行（dev）と `v*` タグ（本番）に変えた。動かすとイメージを push し、保存料がかかる。
  - 緩和: 次に dev イメージが要るときに手動で動かし、結果を確かめる。

- **日付のない項目が RSS に 1 件でもあると、収集全体が止まる。**
  - 内容: `convert_to_entry_item` が `published_parsed` の無い項目で `TypeError` を出す（実行して確認）。以前からの動作で、#226 では変えていない。
  - 待ち: その項目を飛ばすか、収集時刻を使うかは持ち主の判断。
- **backend のイメージは起動しない恐れがある（未確認）。**
  - 内容: `backend/genai/Dockerfile.prd` と `Dockerfile.dev` は、Python 3.13 で作った環境を `python:3.15.1` のイメージへコピーしている。
  - 緩和: 次にイメージを作る前に、版をそろえて手元で起動を確かめる。

## Context the Next Actor Needs

- ほかの clone では `git branch -m develop main`、`git fetch --prune`、`git branch -u origin/main main` のあと、`bash .tbd/bin/tbd setup` を実行する。
- CI、hook、認証、`justfile` などの変更は、queue で人の承認を待つ。`git land` が出す `/tbd approve <sha>` の行を、人が issue にコメントする。
- CI のイメージ作成は、Podman ではなく Docker を使っている。`frontend/web/cloudbuild.yaml` は使われていない。どちらも #224 では触っていない。
- anchor の付いた宣言（例 `def latest_all`）の名前を変えたり消したりすると、`just glossary check` と CI の Glossary が落ちる。直すのは `glossary/Glossary/Advena.lean` の anchor と定義の方。
- `glossary/docs/generated/` は手で編集しない。Claude Code のフックが拒む。作り直すのは `just glossary generate`。
- この clone は `core.hooksPath=.githooks` にしてある。pre-commit が `just glossary generated-check` を走らせる。
- `git land` は push の前に `just check-fast` を走らせる。全体の検査は `just check`。
- ルートの `just check` には elan、Java 17 以上、bun、uv が要る。モデル検査だけで数分かかる。
- 用語集を続けるときは `/provable-glossary` スキルを使い、まず `python3 ~/.claude/skills/provable-glossary/scripts/status.py .` を実行する。

## Relevant Files and Commands

- `glossary/README.md` — 用語集の入口。わかったこと、限界、規則の例外
- `glossary/docs/findings.md` — 反例、実装で再現する手順、モデルの限界
- `glossary/docs/production-policy.md` — 修正案の 4 条項と検査結果
- `just check` — 全言語のローカルゲート
- `git land` — 変更を queue に出し、`main` に入るまで待つ
- `just ci-times tbd-queue.yaml` — CI の job ごとの時間（p50 と p95）
- `.tbd/config.yaml` — 変更の大きさの上限、承認の要るパス
- `just glossary check` / `just glossary generate` — 用語集の検査と、生成文書の作り直し
- `just install-json2ts check-generated` — 生成された entity の型の確認
