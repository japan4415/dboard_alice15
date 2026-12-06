# アーキテクチャ設計（Lean 4 × atopile × build123d — ver.2）

本ドキュメントでは、`dboard_alice15` ver.2（有線 Pro Micro・3D プリント一体造形ガスケットケース・別体 1.5 mm スイッチプレート）における **2 段階検証アーキテクチャ**、**Single Source of Truth（SSOT）設計**、および **座標系・証明モデル** を定義します。

---

## 1. 設計方針

1. **SSOT による ECAD / MCAD 連動**: すべての座標・角度・ガスケット寸法・肉厚・ピン割当を `formal/DboardAlice15/Spec.lean` に集約し、Lean 4 の形式証明を通過した場合のみ `spec/dboard_alice15.verified.json` を出力します。
2. **3D プリント最適化（ver.2）**:
   - 有線 24 ピン Pro Micro（`U1`）を基板背面左端（`(-26.0, 114.0)`）へ配置し、電池ホルダー・電源スライド SW を撤去して薄型化（下部キャビティ `6.0 mm`）。
   - ボトムケースは 5° ウェッジ一体造形（印刷時は 5° 接地面を `Z = 0` に自動配置）、トップケースは Pro Micro 保護デッキ一体型（印刷時は天面を `Z = 0` に 180° 反転しサポートレス印刷）。
   - 別体 1.5 mm スイッチプレート（FR4 / アルミ / アクリル）の外周 9 タブを 3.0 mm → 2.0 mm 圧縮の PORON / シリコンガスケットで挟み、10 箇所の M3 ヒートセットインサートで上下ケースを締結します。

---

## 2. 2 段階検証モデル（Tier 1 / Tier 2）

### Tier 1：Lean 4 による形式検証（設計不変条件）
- **対象ファイル**: `formal/DboardAlice15/{Geometry,Electrical,Spec,Proofs}.lean`
- **数値表現**: 浮動小数点（`Float`）を使わず、すべて **整数マイクロメートル（µm）**・**整数ミリボルト（mV）**・**0.1 Ω 単位（dΩ）** で厳密表現します。
- **保守的 OBB 包含**: 回転キー（±15°）の `cos`/`sin` は 10,000 倍固定小数（`9659`, `2588`）に `+10 µm` の保守パディングを加え、`deg0` の奇数幅キーも含めて切り上げで外接評価しています。
- **証明済み不変条件（全 16 定理・`sorry` ゼロ）**:

| カテゴリ | 定理名 | 保証内容 |
|---|---|---|
| 外形幾何 | `board_outline_is_convex_ccw` | 基板外枠 6 角形が厳密に凸かつ CCW 巻き |
| キー数・スタビ | `key_count_is_65`, `stabilized_key_count_is_5` | 総キー数 = 65、2U 以上スタビライザー搭載キー = 5（`SW5`, `SW6`, `SW55`, `SW65`, `SW67`） |
| プレート穴非干渉 | `plate_cutouts_separated_by_4_3mm` | 全 2,080 組のスイッチ＋スタビライザー穴（`30.88 × 15.0 mm`）が ≥ 4.30 mm 分離 |
| キーキャップ非干渉 | `keycaps_separated_by_0_8mm` | 全 2,080 組の回転キーキャップが ≥ 0.80 mm 分離 |
| 外枠内包（キー） | `plate_cutouts_inside_board_by_2_4mm` | 全スイッチ・スタビライザー穴 4 隅が外枠エッジから ≥ 2.40 mm 内側 |
| 外枠内包（部品） | `non_key_components_inside_board` | 全 4 電子部品（`U1`, `SW68`, `D68`, `R1`）が外枠エッジから ≥ 0.70 mm 内側 |
| 部品間非干渉 | `same_side_components_non_overlapping` | 同面部品同士が ≥ 5.00 mm 分離 |
| 部品・キー非干渉 | `components_disjoint_from_switches`, `components_disjoint_from_keycaps` | 全電子部品がスイッチ穴と ≥ 3.00 mm、キーキャップと ≥ 1.00 mm 分離 |
| ガスケット・肉厚 | `gasket_case_spec_valid`, `gasket_stackup_height_proven` | チルト 0〜8°、床厚 ≥ 2.5 mm、MX 5.0 mm 座面、ハンダピン＋最大 1.5 mm たわみ余裕、ガスケット圧縮率 20〜50%、Pro Micro 天井余裕 ≥ 2.0 mm、外周壁厚 ≥ 4.0 mm、M3 インサート周囲肉厚 ≥ 2.0 mm |
| マトリクス整合 | `matrix_bounds_valid`, `matrix_cells_unique`, `key_refs_unique` | 全 65 キーが 10×8 範囲内で単射、リファレンス名一意 |
| MCU ピン整合 | `mcu_pins_valid_and_unique` | 有線 24 ピン Pro Micro の 23 ピン割当が `1..24` 内で重複ゼロ |
| 電気定格 | `electrical_ratings_safe` | `R1 = 150 Ω` により 3.3V（RP2040）と 5.0V（ATmega32U4）の両方で LED 電流が 5〜25 mA の安全範囲内 |

> **信頼境界メモ**: `Proofs.lean` では 2,080 ペアの SAT 評価を約 2 秒で完了させるため `native_decide` を使用しています（純粋カーネル還元 `decide` ではなく Lean コンパイラ `Lean.ofReduceBool` を信頼境界に含みます）。

### Tier 2：ドメインツールによる実形状・物理検証
1. **atopile（`ecad/`）**:
   - `ecad/sync_from_spec.py` が `spec/dboard_alice15.verified.json` から `ecad/elec/src/matrix_generated.ato`（65 キー + 23 ピン）を自動生成。
   - `ato --non-interactive build` で 3.3V / 5.0V 両対応 LED 電流アサーション（`8.68 ± 1.19 mA`, `20.02 ± 1.53 mA`）・134 部品 BOM・KiCad ネットリストを出力。
2. **build123d / OpenCASCADE（`mcad/`）**:
   - `mcad/generate_cad.py` が `bottom_case`（5° ウェッジ）、`top_case`（Pro Micro カバーデッキ付き）、`switch_plate`（5 スタビライザー穴＋9 ガスケットタブ）、18 個の圧縮ガスケットを生成。
   - 23 項目の 3D B-Rep ブーリアン積体積チェック（全 65 キーキャップ vs トップケース、最大 1.5 mm たわみ時のハンダピン底面干渉、ガスケットと M3 インサート、12×7 mm USB-C プラグ抜け空間を含む）ですべて `0.000000 mm³` を検証。

---

## 3. 座標系・Z 軸スタックアップ規約

- **平面座標**: Y 上向き正、CCW 正角度（既存 KiCad PCB からは `y_cad = -y_kicad` 変換）。
- **基板ローカル Z 座標（タイピング面基準・5° 傾斜前）**:
  - `Z = -3.0 mm`（前端）〜 `-15.3 mm`（後端）: 5° 傾斜するボトムケース底面（机接地面）
  - `Z = 0.0 mm`: ボトムケース内部キャビティ底面
  - `Z = 6.0 .. 7.6 mm`: PCB（1.6 mm）※ハンダピンは下端 `Z = 2.7 mm`、最大 1.5 mm たわみ時でも `Z = 1.2 mm > 0`
  - `Z = 9.1 .. 11.1 mm`: 下部圧縮ガスケット（2.0 mm）
  - `Z = 11.1 mm`: **上下ケース合わせ面（パーティングライン）** / スイッチプレート底面
  - `Z = 11.1 .. 12.6 mm`: 別体スイッチプレート（1.5 mm）
  - `Z = 12.6 .. 14.6 mm`: 上部圧縮ガスケット（2.0 mm）
  - `Z = 18.1 mm`: Pro Micro ベイ天井 / USB-C 開口上端（`U1` 上端 `16.1 mm` に対し 2.0 mm 余裕）
  - `Z = 20.1 mm`: トップケース天面（反転して `Z = 0` で印刷）
