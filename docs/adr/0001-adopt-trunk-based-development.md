# 1. Trunk-Based Development を commit queue で運用する

**Date:** 2026-12-26
**Status:** Accepted

## Context

これまでは `develop` と `main` の 2 本を使い、変更は PR で入れていた。
`main` は 2026-07-18 から止まり、`develop` より 137 コミット遅れていた。
マージ済みの作業ブランチも 16 本残っていた。
`develop` に push するたびに dev イメージを Artifact Registry に送り、保存料が増えていた。
Cloud Run への deploy は手動なので、push のたびにイメージを作る必要は無い。

## Decision

trunk を `main` の 1 本にし、変更は `tbd` の commit queue だけを通して入れる。PR は使わない。
Docker イメージは、dev は Build and Push の手動実行、本番は `v*` タグのときだけ push する。

## Consequences

### Positive

- `main` には、Test、Format、Glossary をすべて通ったコミットだけが入る。
- 変更を取り込んでも、保存料は増えない。

### Negative

- Dependabot は更新の PR を作れない。脆弱性アラートを人かエージェントが見て、依存を更新する。
- 文書だけの変更も全検査を待つ。一番長い Glossary に約 5 分かかる。
- dev イメージが要るときは、手で workflow を動かす。

### Neutral

- 古い `main` の先端は、タグ `archive/main-2026-07-18` に残した。
- CI、hook、認証、`justfile` などの変更には、人の承認が要る（`.tbd/config.yaml` の `sensitive_paths`）。
