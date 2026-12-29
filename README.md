# dboard_alice15

**`Seeed Studio XIAO nRF52840`（技適 `211-220207`・端面スルーホール直付け／JLCPCB 即納在庫両対応）＋ `74HC595D` × 2（Basic）＋ RMK（Rust / Embassy / Vial）＋ 65 キー Alice 風（±15°）MJF 3D プリントガスケットマウント自作キーボード**のハードウェア＋ファームウェア設計リポジトリです。

オリジナルの ver.1（BLE Micro Pro 無線版 KiCad 5 / DXF / DWG / Illustrator）資産をそのまま保持しつつ、AI との協調開発・JLCPCB 片面 Economic PCBA・JLC3DP MJF 造形・JLCCNC アルミプレート・RMK 自動生成・形式検証を一気通貫で行う **ver.4 Code-First パイプライン（Lean 4 × atopile × RMK × build123d）** を実装しています。

---

## ハードウェア仕様（ver.4：XIAO nRF52840・2× 74HC595D・RMK・MJF 肉抜きガスケット）

| 項目 | 仕様 |
|---|---|
| **キー数・レイアウト** | 65 キー（中央左右各 18 キーを **±15°** 傾斜、外側 29 キーは `0°` 水平、2U 以上スタビライザー搭載 5 キー） |
| **マイコン** | **`Seeed Studio XIAO nRF52840`**（技適 `211-220207`、2.54 mm 端面スルーホール、USB-C / ESD / BQ25101 LiPo 充電 / 3.3V LDO / リセット SW / UF2 ブートローダー全内蔵）<br>秋月電子（1,780 円）の手はんだも、JLCPCB 即納在庫（`C17209540`, `\$10.77`, Economic OK）の丸投げ PCBA も同一基板で両対応 |
| **キーマトリクス** | **8 行 × 10 列**（`row0`–`row7` → XIAO `D0..D7` 入力、`col0`–`col9` ← JLCPCB Basic **`74HC595D` (`C5947`) × 2** SPI 駆動、`1N4148W` SOD-123 × 65、完全 NKRO） |
| **電源・LED・テスト** | XIAO 内蔵 USB-C / 充電 / 3.3V 電源 ＋ 親基板に左側面物理電源 SW（`PCM12SMTR`）・バッテリー JST-PH（`XY-S2B-PH-SM4-TB`）・薄型 1S LiPo（`381634` 250 mAh）・**`74HC595` 余り出力 `Q10` 駆動ロゴ LED**（330 Ω Basic, `3.94 mA`）・SMD テストポイント × 5 |
| **PCBA 製造最適化** | 全ハンダ実装 SMD 部品を **`.top` 片面統一**（Basic 6 種＋Extended 2〜3 種のみ、全品 JLCPCB 実在庫・Min 1・Economic PCBA 対応） |
| **ファームウェア** | **RMK（Rust / Embassy / Vial）**（`board = "XIAO BLE"`, `Hc595Matrix`, USB/BLE 両対応、`firmware/rmk/` へ自動生成、自分で Rust を自由にカスタマイズ可能）※同一基板で ZMK `595` ドライバも動作可能 |
| **マウント方式・ケース** | **ガスケットマウント**（別体 1.5 mm アルミ 5052 プレートの 9 タブを 3.0 → 2.0 mm 圧縮 PORON で挟持）＋一体造形 MJF 3D プリント上下シェル（**チルト 5°・外周 2.5 mm シェル徹底肉抜き＋補強リブ・MJF `≤ 370 mm` 対応**、M3 ヒートセットインサート × 10） |
| **完成外形（机上 5° 設置時）** | `369.82 × 138.60 × 32.89 mm`（トップ厚 `7.50 mm`、合計体積 `245.66 cm³`） |

---

## Code-First 6 ステージ検証パイプライン

```text
formal/ (Lean 4)            仕様定義（SSOT）＋ 18 個の幾何/RF/電気定理 ＋ 12 個の回路レビュー定理（Sec 2-9）
   │  lake build && lake exe export-spec
   ▼
spec/dboard_alice15.verified.json   証明書付きマスターデータ（直接編集禁止）
   ├──────────────────────────────────┬────────────────────────────┐
   ▼                                  ▼                            ▼
ecad/ (atopile)                  firmware/ (RMK)              mcad/ (build123d / OCCT)
 ・145 部品片面 PCBA BOM          ・Rust/Embassy Hc595Matrix   ・MJF 肉抜き上下 STL/STEP
 ・74HC595 LED 電流アサーション    ・keyboard.toml / vial.json  ・別体 1.5 mm アルミプレート DXF
 ・KiCad ネットリスト出力          ・65 キー BLE/USB + Vial     ・43 項目の 3D B-Rep 干渉検査
   │
   ▼  lake exe verify-netlist
formal/NetlistErc.lean      実 KiCad ネットリストに対する 12 ルール ERC 検証（Sec 2-10）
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
- `ecad/build/default.net`, `ecad/build/default.csv` — KiCad ネットリストと全145点の設計用部品表（発注用 BOM は別途生成）
- `firmware/rmk/` — RMK（Rust / Embassy / Vial）プロジェクト（`Cargo.toml`, `keyboard.toml`, `vial.json`, `src/main.rs`）
- `mcad/outputs/`（Git 管理外）— `bottom_case_print.stl`, `top_case_print.stl`, `switch_plate.{dxf,svg,step,stl}`, `full_assembly.{step,stl,glb}`

[ver.4 の KiCad プロジェクト](ecad/dboard_alice15.kicad_pro) から [配置・配線済みの2層基板](ecad/dboard_alice15.kicad_pcb) を開けます。全145部品とフットプリントを同梱しています。第3段階で配置とネットリストを照合し、`kicad-cli` があれば DRC も実行します。[基板の更新・検証手順](docs/DEVELOPMENT.md#kicad)を参照してください。ルート直下の基板と Gerber は ver.1 用です。

[JLCPCB 用の発注データと確認手順](docs/JLCPCB.md)に沿って、一括検証後に `uv run ecad/generate_jlcpcb.py` を実行すると、`ecad/build/jlcpcb/` に Gerber・ドリルの ZIP と表面75点の BOM・CPL を生成できます。電源スイッチ K1 は PCM12SMTR（C221841）を指定します。

---

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `formal/` | **Lean 4** プロジェクト（SSOT・幾何/RF Keep-out/回路レビュー Sec 2-9 形式証明・実ネットリスト ERC 検証器 `NetlistErc.lean`・JSON エクスポータ） |
| `spec/` | Lean 4 が証明通過後にのみ出力する検証済みマスター JSON |
| `ecad/` | **atopile** JLCPCB 片面 Economic PCBA 回路プロジェクト（`.ato` 定義・仕様同期スクリプト） |
| `firmware/` | **RMK（Rust / Vial）** プロジェクト自動生成スクリプトおよび生成物（`firmware/rmk/`） |
| `mcad/` | **build123d** パラメトリック CAD 生成スクリプト・43 項目 3D 干渉検査 |
| `scripts/` | 一括検証スクリプト（`verify_all.sh`） |
| `docs/` | 設計アーキテクチャ・開発ガイド |
| `AGENTS.md` | AI コーディングエージェント向けの編集ルール・検証手順 |
| ルート直下の `*.kicad_pcb`, `*.sch`, `*.net`, `gbr/`, `*.dxf`, `*.dwg`, `*.ai` | オリジナル ver.1（BLE Micro Pro 版）の既存設計資産 |

---

## ドキュメント

- [アーキテクチャ・検証モデル詳細（docs/ARCHITECTURE.md）](docs/ARCHITECTURE.md)
- [開発ワークフロー・変更手順ガイド（docs/DEVELOPMENT.md）](docs/DEVELOPMENT.md)
- [AI エージェント向け運用ルール（AGENTS.md）](AGENTS.md)
