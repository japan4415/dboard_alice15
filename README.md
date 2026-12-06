# dboard_alice15

**Raytac `MDBT50Q-1MV2`（nRF52840・技適取得済）オンボード PCBA・USB-C ＆ 薄型 LiPo 無線両対応・65 キー Alice 風（±15°）ガスケットマウント自作キーボード**のハードウェア＋ファームウェア設計リポジトリです。

オリジナルの ver.1（BLE Micro Pro 無線版 KiCad 5 / DXF / DWG / Illustrator）資産をそのまま保持しつつ、AI との協調開発・JLCPCB PCBA・3D プリント造形・ZMK 自動生成・形式検証を一気通貫で行う **ver.3 Code-First パイプライン（Lean 4 × atopile × ZMK × build123d）** を実装しています。

---

## ハードウェア仕様（ver.3：MDBT50Q-1MV2 PCBA・ZMK・3D プリントガスケット）

| 項目 | 仕様 |
|---|---|
| **キー数・レイアウト** | 65 キー（中央左右各 18 キーを **±15°** 傾斜、外側 29 キーは `0°` 水平、2U 以上スタビライザー搭載 5 キー） |
| **マイコン（PCBA 直載せ）** | **Raytac `MDBT50Q-1MV2`**（nRF52840、技適取得済 `018-180280`、61 パッド LGA、高さ `2.05 mm`、LCSC `C5118826`） |
| **キーマトリクス** | **10 行 × 8 列**（`row0`–`row9`, `col0`–`col7`、`1N4148W` SOD-123 ダイオード × 65） |
| **電源・充電回路** | USB-C（`TYPE-C-31-M-12` + `USBLC6-2SC6` ESD 保護 + **500 mA PTC ヒューズ `SMD0805P050TF`**）+ `MCP73831` 1S LiPo 充電（100 mA / 0.4C + **充電状態 LED**）+ `AO3401A`/`SS14` 自動電源切替 + `AP2112K-3.3` LDO + `MSK12C02` 左側面電源 SW + 薄型 LiPo（`381634` 250 mAh） |
| **センシング・デバッグ** | 1.0 MΩ / 2.0 MΩ Basic バッテリー ADC 分圧（`P0.02/AIN0`、待機消費 `1.4 µA`）、GPIO 制御ロゴ LED（`P1.00`, 100 Ω）、天面アクセスリセット SW（`P0.18` + **10 kΩ / 100 nF RC フィルタ**）、SWD 4 ピンパッド、**主要レール・GND テストポイント × 7** |
| **PCBA 製造最適化** | 全ハンダ実装 SMD 部品を **`.top` 片面統一**（`MDBT50Q-1MV2` `C5118826` プリオーダー込みで JLCPCB 片面 Economic PCBA フル実装対応・Extended 8 種） |
| **ファームウェア** | **ZMK + ZMK Studio**（USB / BLE 自動切替、ディープスリープ、技適準拠 `0 dBm`、`firmware/zmk/` へ自動生成） |
| **マウント方式・ケース** | **ガスケットマウント**（別体 1.5 mm アルミ/FR4 プレートの 9 タブを 3.0 → 2.0 mm 圧縮 PORON で挟持）＋一体造形 3D プリント上下シェル（**チルト 5°・底面ウェッジ肉抜き＋補強リブ・MJF PA12 造形枠 `≤ 370 mm` 対応**、M3 ヒートセットインサート × 10） |
| **完成外形（机上 5° 設置時）** | `369.82 × 138.60 × 32.89 mm`（トップケース厚わずか `7.50 mm`・MJF PA12 / SLA 両対応） |

---

## Code-First 6 ステージ検証パイプライン

```text
formal/ (Lean 4)            仕様定義（SSOT）＋ 18 個の幾何/RF/電気定理 ＋ 13 個の回路レビュー定理（Sec 2-9）
   │  lake build && lake exe export-spec
   ▼
spec/dboard_alice15.verified.json   証明書付きマスターデータ（直接編集禁止）
   ├──────────────────────────────────┬────────────────────────────┐
   ▼                                  ▼                            ▼
ecad/ (atopile)                  firmware/ (ZMK)              mcad/ (build123d / OCCT)
 ・167 部品 PCBA BOM              ・nRF52840 ボード (.dts)      ・印刷姿勢上下 STL/STEP
 ・5 物理アサーション              ・ZMK Studio ±15° レイアウト  ・別体 1.5 mm プレート DXF/SVG
 ・KiCad ネットリスト (106 ネット) ・65 キー BLE キーマップ      ・33 項目の 3D B-Rep 干渉検査
   │
   ▼  lake exe verify-netlist
formal/NetlistErc.lean      実 KiCad ネットリストに対する 14 ルール ERC 検証（Sec 2-10）
```

---

## クイックスタート（ローカル完結・CI なし）

```bash
# 1. Python 3.12 仮想環境の作成と依存インストール
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 2. 全 6 ステージの一括検証・生成（所要約 10 秒）
./scripts/verify_all.sh
```

成功すると以下が出力されます：
- `spec/dboard_alice15.verified.json` — Lean 4 証明済みマスターデータ
- `ecad/build/default.net`, `ecad/build/default.csv` — KiCad ネットリスト（106 ネット）・167 部品 PCBA BOM（Lean 4 ERC 14 ルール検証済）
- `firmware/zmk/` — ZMK 独自ボード定義（`dboard_alice15_v3`）・ZMK Studio 物理レイアウト・キーマップ
- `mcad/outputs/`（Git 管理外）— `bottom_case_print.stl`, `top_case_print.stl`, `switch_plate.{dxf,svg,step,stl}`, `full_assembly.{step,stl,glb}`

---

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `formal/` | **Lean 4** プロジェクト（SSOT・幾何/RF Keep-out/回路レビュー Sec 2-9 形式証明・実ネットリスト ERC 検証器 `NetlistErc.lean`・JSON エクスポータ） |
| `spec/` | Lean 4 が証明通過後にのみ出力する検証済みマスター JSON |
| `ecad/` | **atopile** JLCPCB PCBA 回路プロジェクト（`.ato` 定義・仕様同期スクリプト） |
| `firmware/` | **ZMK + ZMK Studio** ボード定義・キーマップ自動生成スクリプトおよび生成物（`firmware/zmk/`） |
| `mcad/` | **build123d** パラメトリック CAD 生成スクリプト・29 項目 3D 干渉検査 |
| `scripts/` | 一括検証スクリプト（`verify_all.sh`） |
| `docs/` | 設計アーキテクチャ・開発ガイド |
| `AGENTS.md` | AI コーディングエージェント向けの編集ルール・検証手順 |
| ルート直下の `*.kicad_pcb`, `*.sch`, `*.net`, `gbr/`, `*.dxf`, `*.dwg`, `*.ai` | オリジナル ver.1（BLE Micro Pro 版）の既存設計資産 |

---

## ドキュメント

- [アーキテクチャ・検証モデル詳細（docs/ARCHITECTURE.md）](docs/ARCHITECTURE.md)
- [開発ワークフロー・変更手順ガイド（docs/DEVELOPMENT.md）](docs/DEVELOPMENT.md)
- [AI エージェント向け運用ルール（AGENTS.md）](AGENTS.md)
