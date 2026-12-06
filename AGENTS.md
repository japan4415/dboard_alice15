# AGENTS.md — AI コーディングエージェント向け開発ルール

このリポジトリ（`dboard_alice15`）でハードウェア・回路・CAD の編集を行う AI エージェントは、以下のルールを厳守してください。

## 1. Single Source of Truth（SSOT）ルール
- **直接編集禁止（自動生成ファイル）**:
  - `spec/dboard_alice15.verified.json`（Lean 4 の `lake exe export-spec` が生成）
  - `ecad/elec/src/matrix_generated.ato`（`ecad/sync_from_spec.py` が生成）
  - `firmware/rmk/` 配下（`firmware/generate_rmk.py` が生成）
- キー座標・回転角・基板外形・電子部品位置・Z 軸スタックアップ・マトリクス結線・MCU ピン割当を変更する場合は、**必ず `formal/DboardAlice15/Spec.lean` を編集**してください。
- 既存オリジナルの KiCad / DXF / DWG / AI / `gbr/` ファイルは、ユーザーから明示的な指示がない限り変更・削除しないでください。

## 2. 形式証明の整合性ルール
- `formal/` 配下（`Proofs.lean`, `SchematicChecklist.lean` 等）に **`sorry` やアドホックな `axiom` を追加してはいけません**。
- 証明が失敗した場合、正当な設計要件変更でない限り定理を緩めず、まず `Spec.lean` の座標・寸法・ピン割当や回路のミスを修正してください。
- 座標系は **Y 上向き正・CCW 正角度・単位 µm（JSON/CAD は mm）** です。KiCad 座標（Y 下向き正）を取り込む際は `y_cad = -y_kicad` かつ回転符号を必ず確認してください。

## 3. 必須の検証コマンド（ローカル完結・CI なし）
本リポジトリは個人開発のためリモート CI は設けていません。変更後は、完了報告やマージの前に必ずローカルのリポジトリルートで以下を実行し、全 6 ステージ（Lean 4 形式証明＋回路チェックリスト Sec 2–9 → 同期 → atopile PCBA ビルド → Lean 4 実ネットリスト ERC Sec 2–10 → RMK 生成 → build123d 3D 干渉検査）の通過を確認してください：

```bash
./scripts/verify_all.sh
```

- `atopile` を単体実行する場合は対話プロンプトを避けるため、常に `--non-interactive` を付けて実行してください：
  ```bash
  (cd ecad && ../.venv/bin/ato --non-interactive build)
  ```
- `mcad/outputs/`・`ecad/build/`・`formal/.lake/`・`.venv/` はビルド生成物のためコミットしないでください。
