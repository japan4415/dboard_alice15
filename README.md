# dboard_alice15

**BLE Micro Pro 搭載・ワイヤレス対応の 65 キー Alice 風（±15°）自作キーボード**のハードウェア設計リポジトリです。

オリジナルの KiCad 5 / DXF / DWG / Illustrator 設計資産に加え、AI との協調開発・自動検証を前提とした **Code-First ハードウェア設計パイプライン（Lean 4 × atopile × build123d）** を導入しています。

---

## ハードウェア仕様（ver.1.1）

| 項目 | 仕様 |
|---|---|
| **キー数・レイアウト** | 65 キー（中央左右各 18 キーを **±15°** 傾斜、外側 29 キーは `0°` 水平、左右 2.75U 分割スペースバー） |
| **マイコン** | **BLE Micro Pro**（Pro Micro 互換 24 ピン + `GND`/`BAT` 計 26 ピン） |
| **キーマトリクス** | **10 行 × 8 列**（`row0`–`row9`, `col0`–`col7`、1N4148W 相当 SMD 1206 ダイオード × 65） |
| **対応スイッチ** | Cherry MX / Alps 両対応フットプリント（`ver.1.kicad_pcb`） |
| **電源回路** | 単 4 電池ホルダー（Keystone `BK-82`）× 2 直列 + 電源スライドスイッチ（`GT11-MABE`）→ `BAT` ピン |
| **周辺部品** | リセットスイッチ（`SW68`）、ロゴ用 LED（`D68`）+ 電流制限抵抗（`R1`: `66.5 Ω`） |
| **基板外形・層数** | 2 層基板（板厚 `1.6 mm`）、6 角形凸外枠（約 `351.8 × 118.2 mm`） |
| **ケース総外形（積層構成）** | `365.82 × 132.24 × 28.60 mm`（ボトム 3.0 + 下部キャビティ 13.0 + PCB 1.6 + 隙間 3.5 + プレート 1.5 + ベゼル 6.0 mm） |

---

## Code-First 検証パイプライン

```text
formal/ (Lean 4)            仕様定義（SSOT）＋ 14 個の幾何・電気定理を形式証明
   │  lake build && lake exe export-spec
   ▼
spec/dboard_alice15.verified.json   証明書付きマスターデータ（直接編集禁止）
   ├───────────────────────────────┐
   ▼                               ▼
ecad/ (atopile)                mcad/ (build123d / OpenCASCADE)
 ・65 キーマトリクス自動同期      ・トッププレート / アクリル積層ケース生成
 ・物理単位アサーション検証       ・20 項目の 3D B-Rep 干渉検査（交差体積 = 0）
 ・KiCad ネットリスト・BOM 出力   ・STEP / STL / GLB / DXF / SVG 出力
```

---

## クイックスタート

### 前提ツール
- **Lean 4**（[elan](https://github.com/leanprover/elan) 経由で `formal/lean-toolchain` 指定の `v4.36.0` を自動利用）
- **uv**（Python 3.12 仮想環境および `atopile` / `build123d` の管理）

### 環境構築 & 全検証実行

```bash
# 1. Python 3.12 仮想環境の作成と依存インストール
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. Lean 4 証明 → JSON 生成 → atopile ビルド → build123d CAD 生成 & 3D 干渉検査を一括実行
./scripts/verify_all.sh
```

成功すると以下が出力されます（所要時間：約 8 秒）：
- `spec/dboard_alice15.verified.json` — 証明済み仕様データ
- `ecad/build/default.net`, `ecad/build/default.csv` — KiCad ネットリスト・137 部品 BOM
- `mcad/outputs/` — `*.step`, `*.stl`, `*.glb`, `*.dxf`, `*.svg`（Git 管理外・毎回再生成可能）

---

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `formal/` | **Lean 4** プロジェクト（SSOT・幾何/電気の形式証明・JSON エクスポータ） |
| `spec/` | Lean 4 が証明通過後にのみ出力する検証済みマスター JSON |
| `ecad/` | **atopile** 回路プロジェクト（`.ato` 定義・仕様同期スクリプト） |
| `mcad/` | **build123d** パラメトリック CAD 生成スクリプト・3D 干渉検査 |
| `scripts/` | 一括検証スクリプト（`verify_all.sh`） |
| `docs/` | 設計アーキテクチャ・開発ガイド |
| `AGENTS.md` | AI コーディングエージェント向けの編集ルール・検証手順 |
| ルート直下の `*.kicad_pcb`, `*.sch`, `*.net`, `gbr/`, `*.dxf`, `*.dwg`, `*.ai` | オリジナルの KiCad 5 基板・製造ガーバー・既存 CAD/Illustrator 資産 |

---

## ドキュメント

- [アーキテクチャ・検証モデル詳細（docs/ARCHITECTURE.md）](docs/ARCHITECTURE.md)
- [開発ワークフロー・変更手順ガイド（docs/DEVELOPMENT.md）](docs/DEVELOPMENT.md)
- [AI エージェント向け運用ルール（AGENTS.md）](AGENTS.md)
