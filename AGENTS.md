# AI 共通運用ルール（Antigravity / ChatGPT Pro 共通）

このリポジトリは **Antigravity** と **ChatGPT Pro（Codex含む）** の2つのAIが共同で開発・レビュー・監視を行う研究ハブです。
どちらのAIが作業する場合も、以下のルールを必ず守ってください。

## 1. 言語ルール
- すべての会話、作業計画、研究記録、目録、レビューコメント、コード内コメントは **日本語** で記述する。

## 2. データの保存先ルール（最重要）
- **GitHub（このリポジトリ）に置くもの**：
  - ソースコード（Python / Lua / C++ / Shell）、設定ファイル（`.param`, `.waypoints`, YAML/JSON）
  - 研究記録（`lab-notes/`）、データ目録（`CATALOG.md`, `catalog.csv`）、設計・レビュー記録（`reviews/`）
- **Google Drive（`Drone_Research_Master/`）に置くもの**：
  - フライトログ（`.tlog`, `.rlog`, `.bin`）、動画・画像、CAD/STL/STEP、大容量ZIP・論文PDF
  - ※GitHubには重い生データを絶対にコミットしないこと（`.gitignore` 参照）。

## 3. 目録と研究記録の更新ルール
- 新しい実験データやログを Google Drive に追加したら、必ず **`CATALOG.md`** と **`catalog.csv`** の両方に1行追記する。
- 実験・コード変更・設計判断を行ったら、**`lab-notes/YYYY-MM-DD_<トピック>.md`** に記録を残す（`lab-notes/TEMPLATE.md` を使用）。
- ファイル・フォルダを移動・削除する場合は、**必ず事前に移行先でのファイル数・サイズ（必要ならSHA-256）を照合**し、ユーザー確認なしで元データを消さない。

## 4. 2つのAIの役割分担と相互レビュー・監視
- **Antigravity（実務・ローカル実行・整理担当）**：
  - ローカルPCでのログ解析、一括整理、Google Drive へのアップロード・照合、コード実装・テスト、Git push
- **ChatGPT Pro / Codex（レビュー・設計監査・調査担当）**：
  - GitHubリポジトリやPRのコードレビュー、研究記録の論理・抜け漏れ監査、先行研究調査、設計提案
- **相互レビュー手順**：
  1. 大きめの変更は `main` に直接入れず、作業ブランチ（例：`feat/xxx`, `exp/2026-12-xx`）で作業して Pull Request を作成する。
  2. もう一方のAIが差分と `CATALOG.md` / `lab-notes/` の整合性をレビューし、必要に応じて `reviews/YYYY-MM-DD_<テーマ>.md` に記録する。
  3. 監視チェック項目：
     - `CATALOG.md` と `catalog.csv` の内容にズレがないか
     - 新しい実験ログに研究記録（`lab-notes/`）が紐づいているか
     - 重いバイナリが誤ってコミットされていないか
