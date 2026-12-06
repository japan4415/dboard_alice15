# dboard_alice15

**有線 Pro Micro（USB-C）搭載・65 キー Alice 風（±15°）ガスケットマウント自作キーボード**のハードウェア設計リポジトリです。

オリジナルの ver.1（BLE Micro Pro 無線版 KiCad 5 / DXF / DWG / Illustrator）資産をそのまま保持しつつ、AI との協調開発・3D プリント造形・自動検証を前提とした **ver.2 Code-First ハードウェア設計パイプライン（Lean 4 × atopile × build123d）** を実装しています。

---

## ハードウェア仕様（ver.2：有線・3D プリント・ガスケットマウント）

| 項目 | 仕様 |
|---|---|
| **キー数・レイアウト** | 65 キー（中央左右各 18 キーを **±15°** 傾斜、外側 29 キーは `0°` 水平、2U 以上スタビライザー搭載 5 キー） |
| **マイコン** | **有線 24 ピン Pro Micro**（USB-C 背面左端直結、ATmega32U4 5V / RP2040 3.3V 両対応） |
| **キーマトリクス** | **10 行 × 8 列**（`row0`–`row9`, `col0`–`col7`、1N4148W 相当 SMD 1206 ダイオード × 65） |
| **周辺部品** | リセットスイッチ（`SW68`、底面 Ø2.5 mm ピン穴アクセス）、ロゴ LED（`D68`）+ 電流制限抵抗（`R1`: `150 Ω`、3.3V/5.0V 両対応） |
| **基板外形・層数** | 2 層基板（板厚 `1.6 mm`）、6 角形凸外枠（約 `351.8 × 118.2 mm`） |
| **マウント方式** | **ガスケットマウント**（別体 1.5 mm スイッチプレートの 9 タブを 3.0 mm → 2.0 mm 圧縮 PORON/シリコンで挟持） |
| **ケース構造（一体造形）** | 3D プリント上下 2 ピース一体シェル（**チルト 5°**、M3 ヒートセットインサート × 10 箇所、Pro Micro 保護デッキ＋背面 USB-C 開口） |
| **完成外形（机上 5° 設置時）** | `373.82 × 142.79 × 35.23 mm` |

---

## Code-First 検証パイプライン

```text
formal/ (Lean 4)            仕様定義（SSOT）＋ 16 個の幾何・電気定理を形式証明
   │  lake build && lake exe export-spec
   ▼
spec/dboard_alice15.verified.json   証明書付きマスターデータ（直接編集禁止）
   ├───────────────────────────────┐
   ▼                               ▼
ecad/ (atopile)                mcad/ (build123d / OpenCASCADE)
 ・65 キー + 24 ピン配線同期     ・3D プリント上下ケース（印刷姿勢 STL/STEP）
 ・3.3V/5.0V LED 電流検証        ・別体 1.5 mm プレート（スタビライザー＋9 タブ）
 ・KiCad ネットリスト・BOM 出力   ・22 項目の 3D B-Rep 干渉検査（交差体積 = 0）
```

---

## クイックスタート

### 前提ツール
- **Lean 4**（[elan](https://github.com/leanprover/elan) 経由で `formal/lean-toolchain` 指定の `v4.36.0` を自動利用）
- **uv**（Python 3.12 仮想環境および `atopile` / `build123d` の管理）

### 環境構築 & 全検証実行（ローカル完結・CI なし）

```bash
# 1. Python 3.12 仮想環境の作成と依存インストール
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. Lean 4 証明 → JSON 生成 → atopile ビルド → build123d CAD 生成 & 3D 干渉検査を一括実行
./scripts/verify_all.sh
```

成功すると以下が出力されます（所要時間：約 10 秒）：
- `spec/dboard_alice15.verified.json` — 証明済み仕様データ
- `ecad/build/default.net`, `ecad/build/default.csv` — KiCad ネットリスト・134 部品 BOM
- `mcad/outputs/`（Git 管理外・毎回再生成可能）：
  - `bottom_case_print.stl` / `bottom_case.step` — 5° 接地面を `Z = 0` へ配置済みのボトムケース
  - `top_case_print.stl` / `top_case.step` — 天面を `Z = 0` へ反転配置済みのサポートレス印刷用トップケース
  - `switch_plate.{dxf,svg,step,stl}` — 別体 1.5 mm スイッチプレート（FR4 / アルミ / アクリル発注用）
  - `full_assembly.{step,stl,glb}` — 5° 設置状態のフルアセンブリ

---

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `formal/` | **Lean 4** プロジェクト（SSOT・幾何/ガスケット/電気の形式証明・JSON エクスポータ） |
| `spec/` | Lean 4 が証明通過後にのみ出力する検証済みマスター JSON |
| `ecad/` | **atopile** 回路プロジェクト（`.ato` 定義・仕様同期スクリプト） |
| `mcad/` | **build123d** パラメトリック CAD 生成スクリプト・3D 干渉検査 |
| `scripts/` | 一括検証スクリプト（`verify_all.sh`） |
| `docs/` | 設計アーキテクチャ・開発ガイド |
| `AGENTS.md` | AI コーディングエージェント向けの編集ルール・検証手順 |
| ルート直下の `*.kicad_pcb`, `*.sch`, `*.net`, `gbr/`, `*.dxf`, `*.dwg`, `*.ai` | オリジナル ver.1（BLE Micro Pro 版）の KiCad 5 基板・製造ガーバー・既存 CAD/Illustrator 資産 |

---

## ドキュメント

- [アーキテクチャ・検証モデル詳細（docs/ARCHITECTURE.md）](docs/ARCHITECTURE.md)
- [開発ワークフロー・変更手順ガイド（docs/DEVELOPMENT.md）](docs/DEVELOPMENT.md)
- [AI エージェント向け運用ルール（AGENTS.md）](AGENTS.md)
