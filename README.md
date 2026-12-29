# dboard_alice15

65 キーの Alice 配列（±15°）を使った自作キーボードです。分割型の **ver.6** と一体型の **ver.5** を同じ Lean 4 のキー定義から生成します。両方とも XIAO nRF52840、74HC595D、RMK、ガスケットマウントを採用しています。

## ver.6 左右分割・完全無線

![ver.6 の上面図。左30キー、右35キーでケースの間隔は60 mm](docs/ver6-layout.png)

左右に電池と USB-C をそれぞれ搭載し、右手側の入力を BLE で左手側に送ります。PC との接続は左手側で BLE または USB を使います。上面図はケースの CAD と全キーの設計座標から描きました。左右の間隔と向きは自由に変えられます。

基板は JLCPCB、スイッチプレートは JLCCNC に依頼し、上下ケースは Bambu Lab A1 で自宅印刷します。[ver.6 の製造と組み立て](docs/VER6.md#製造と組み立て)に、印刷用 STL の選び方と PORON の購入先・切り出し方をまとめました。左右の基板とケースの設計検証、ファームウェアのビルドまで完了し、実機での動作は未確認です。

---

## ver.5 の配列と製造データ

![ver.5 のキー配置。左右の Space は 2.25U と 2.75U、オレンジは Fn](docs/ver5-layout.png)

左 Space の右端を保ち、左 Fn を中央へ0.5U移しました。右 Fn は右 Shift のすぐ隣に置き、キーキャップの隙間を約1.02 mmに揃えました。USB-C と制御部品を中央付近にまとめ、電源スイッチは左側に残しました。左右の余白を詰め、ケース外幅を ver.4 から25.02 mm短くしました。

[US ANSI 104キーセットの流用方法と入稿手順](docs/VER5.md)に、必要な幅・高さと入稿条件をまとめています。現在の上ケースは無地です。以前の見積もりは仕様変更前の記録です。製造には現行のケース・プレート・基板データを一式で使ってください。

## ハードウェア仕様（ver.5：XIAO nRF52840・2× 74HC595D・RMK・MJF 肉抜きガスケット）

| 項目 | 仕様 |
|---|---|
| **キー数・レイアウト** | 65 キー（中央左右各 18 キーを **±15°** 傾斜、外側 29 キーは `0°` 水平、2U 以上スタビライザー搭載 5 キー） |
| **マイコン** | **`Seeed Studio XIAO nRF52840`**（技適 `211-220207`、2.54 mm 端面スルーホール、USB-C / ESD / BQ25101 LiPo 充電 / 3.3V LDO / リセット SW / UF2 ブートローダー全内蔵）<br>手はんだと JLCPCB での自動実装（`C17209540`）に対応 |
| **キーマトリクス** | **8 行 × 10 列**（`row0`–`row7` → XIAO `D0..D7` 入力、`col0`–`col9` ← JLCPCB Basic **`74HC595D` (`C5947`) × 2** SPI 駆動、`1N4148W` SOD-123 × 65、完全 NKRO） |
| **電源・テスト** | XIAO 内蔵 USB-C / 充電 / 3.3V 電源 ＋ 親基板に左側面物理電源 SW（`PCM12SMTR`）・バッテリー JST-PH（`XY-S2B-PH-SM4-TB`）・薄型 1S LiPo（`381634` 250 mAh）・SMD テストポイント × 5 |
| **PCBA** | JLCPCB Economic PCBA、表面のみ7品番73点を実装。キーのスイッチ65個は手はんだ |
| **ファームウェア** | RMK（Rust / Embassy / Vial）向けにキーマップとコードの雛形を生成。USB/BLE の実機動作は未検証 |
| **マウント方式・ケース** | **ガスケットマウント**（別体 1.5 mm アルミ 5052 プレートの 9 タブを 3.0 → 2.0 mm 圧縮 PORON で挟持）＋一体造形 MJF 3D プリント上下シェル（**チルト 5°・外周 2.5 mm シェル徹底肉抜き＋補強リブ・MJF `≤ 370 mm` 対応**、M3 ヒートセットインサート × 10） |
| **組立モデル外形（机上 5° 設置時）** | `344.80 × 150.65 × 33.94 mm`（トップ厚 `7.50 mm`、上下ケースの合計体積 `236.90 cm³`） |

---

## 6 ステージの検証手順

次の図は ver.5 のファイル構成です。`./scripts/verify_all.sh` は [ver.6 の左右](docs/VER6.md)も一緒に検証します。初代の KiCad 5、DXF、DWG、Illustrator 資産はそのまま残しています。

```text
formal/ (Lean 4)            仕様定義（SSOT）＋ 20 個の幾何/RF/電気定理 ＋ 12 個の回路レビュー定理（Sec 2-9）
   │  lake build && lake exe export-spec
   ▼
spec/dboard_alice15.verified.json   証明書付きマスターデータ（直接編集禁止）
   ├──────────────────────────────────┬────────────────────────────┐
   ▼                                  ▼                            ▼
ecad/ (atopile)                  firmware/ (RMK)              mcad/ (build123d / OCCT)
 ・143 点の設計用 BOM            ・Rust/Embassy Hc595Matrix   ・MJF 肉抜き上下 STL/STEP
 ・実装部品・配線の照合           ・keyboard.toml / vial.json  ・別体 1.5 mm アルミプレート DXF
 ・KiCad ネットリスト出力          ・65 キー BLE/USB + Vial     ・50 項目の 3D B-Rep 干渉検査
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

# 2. 全 6 ステージの一括検証・生成
./scripts/verify_all.sh
```

ver.6 では `spec/v6-{left,right}.verified.json`、`ecad/build/v6_{left,right}.{net,csv}`、`firmware/split/` の配列定義、`mcad/outputs/v6/` の CAD が生成されます。ver.5 の出力先は以下の通りです。
- `spec/dboard_alice15.verified.json` — Lean 4 証明済みマスターデータ
- `ecad/build/default.net`, `ecad/build/default.csv` — KiCad ネットリストと全143点の設計用部品表（発注用 BOM は別途生成）
- `firmware/rmk/` — RMK（Rust / Embassy / Vial）プロジェクト（`Cargo.toml`, `keyboard.toml`, `vial.json`, `src/main.rs`）
- `mcad/outputs/`（Git 管理外）— `bottom_case_print.stl`, `top_case_print.stl`, `switch_plate.{dxf,svg,step,stl}`, `full_assembly.{step,stl,glb}`

[ver.5 の KiCad プロジェクト](ecad/dboard_alice15.kicad_pro) から [配置・配線済みの2層基板](ecad/dboard_alice15.kicad_pcb) を開けます。全143部品とフットプリントを同梱しています。第3段階で配置とネットリストを照合し、`kicad-cli` があれば DRC も実行します。[基板の更新・検証手順](docs/DEVELOPMENT.md#kicad)を参照してください。ルート直下の基板と Gerber は ver.1 用です。

[JLCPCB 用の発注データと確認手順](docs/JLCPCB.md)に沿って、一括検証後に `uv run ecad/generate_jlcpcb.py` を実行すると、`ecad/build/jlcpcb/` に Gerber・ドリルの ZIP と表面73点の BOM・CPL を生成できます。電源スイッチ K1 は PCM12SMTR（C221841）を指定します。

---

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `formal/` | **Lean 4** プロジェクト（SSOT・幾何/RF Keep-out/回路レビュー Sec 2-9 形式証明・実ネットリスト ERC 検証器 `NetlistErc.lean`・JSON エクスポータ） |
| `spec/` | Lean 4 が証明通過後にのみ出力する検証済みマスター JSON |
| `ecad/` | **atopile** JLCPCB 片面 Economic PCBA 回路プロジェクト（`.ato` 定義・仕様同期スクリプト） |
| `firmware/` | **RMK（Rust / Vial）** 一体型の生成物（`rmk/`）と左右分割版の実装（`split/`） |
| `mcad/` | **build123d** パラメトリック CAD 生成スクリプト・3D 干渉検査 |
| `scripts/` | 一括検証スクリプト（`verify_all.sh`） |
| `docs/` | 設計アーキテクチャ・開発ガイド |
| `AGENTS.md` | AI コーディングエージェント向けの編集ルール・検証手順 |
| ルート直下の `*.kicad_pcb`, `*.sch`, `*.net`, `gbr/`, `*.dxf`, `*.dwg`, `*.ai` | オリジナル ver.1（BLE Micro Pro 版）の既存設計資産 |

---

## ドキュメント

- [ver.6 の分割設計、組立モデル、ファームウェアと製造データ](docs/VER6.md)
- [ver.5 のキーキャップ、入稿条件、旧仕様の見積記録](docs/VER5.md)
- [アーキテクチャ・検証モデル詳細（docs/ARCHITECTURE.md）](docs/ARCHITECTURE.md)
- [開発ワークフロー・変更手順ガイド（docs/DEVELOPMENT.md）](docs/DEVELOPMENT.md)
- [AI エージェント向け運用ルール（AGENTS.md）](AGENTS.md)
