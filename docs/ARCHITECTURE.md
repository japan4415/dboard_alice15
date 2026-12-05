# アーキテクチャ設計（Lean 4 × atopile × build123d）

本ドキュメントでは、`dboard_alice15` における **2 段階検証アーキテクチャ**、**Single Source of Truth（SSOT）設計**、および **座標系・証明モデル** の仕様を定義します。

---

## 1. なぜこの構成を採用したか

従来のハードウェア設計では、KiCad（回路・PCB）・AutoCAD（`.dwg`/`.dxf`）・Illustrator（`.ai`）にデータが分断され、以下の課題が生じやすい構造でした。

1. **データ分断（ドリフト）**: 基板のキー位置や外形を変えても、プレートやケース図面に自動追従しない。
2. **バイナリ依存**: `.dwg` / `.ai` は Git 差分レビューが困難で、AI エージェントが直接安全に編集できない。
3. **AI の空間認識ミス**: LLM が座標・回転符号・厚みをわずかに誤るだけで、キーキャップ衝突や部品干渉が発生する。

本リポジトリでは、**Lean 4 を「検証済み SSOT 生成器」**として最上流に置き、`atopile` と `build123d` が同じ証明済み JSON のみを参照する設計でこれらを解消しています。

---

## 2. 2 段階検証モデル（Tier 1 / Tier 2）

すべての形状を Lean 4 だけで証明しようとすると 3D 曲面（フィレットや STEP メッシュ）の扱いが重くなりすぎるため、検証責務を 2 層に分離しています。

### Tier 1：Lean 4 による形式検証（設計不変条件）
- **対象ファイル**: `formal/DboardAlice15/{Geometry,Electrical,Spec,Proofs}.lean`
- **数値表現**: 浮動小数点（`Float`）を使わず、すべて **整数マイクロメートル（µm）**・**整数ミリボルト（mV）**・**0.1 Ω 単位（dΩ）** で厳密表現します。
- **三角関数の保守的近似**:
  - `±15°` の `cos`/`sin` は 10,000 倍固定小数（`9659`, `2588`）で計算し、最大 26 mm の半幅でも切り捨て誤差は `< 1 µm` です。
  - さらに回転 OBB の各半幅へ **+10 µm の保守パディング**を加えることで、整数 OBB が真の実数回転矩形を厳密に包含するようにしています（パディング済み OBB が分離していれば、実数矩形の非干渉が数学的に保証されます）。
- **証明済み不変条件（全 14 定理・`sorry` ゼロ）**:

| カテゴリ | 定理名 | 保証内容 |
|---|---|---|
| 外形幾何 | `board_outline_is_convex_ccw` | 基板外枠 6 角形が厳密に凸かつ CCW 巻き |
| キー数 | `key_count_is_65` | 総キー数が正確に 65 |
| スイッチ穴非干渉 | `switch_cutouts_separated_by_4_8mm` | 全 2,080 組の 14×14 mm スイッチ穴が ≥ 4.80 mm 分離（SAT） |
| キーキャップ非干渉 | `keycaps_separated_by_0_8mm` | 全 2,080 組の回転キーキャップが ≥ 0.80 mm 分離（SAT） |
| 外枠内包（キー） | `switch_cutouts_inside_board_by_2_4mm` | 全スイッチ穴 4 隅が外枠エッジから ≥ 2.40 mm 内側 |
| 外枠内包（部品） | `non_key_components_inside_board` | 全 7 電子部品が外枠エッジから ≥ 0.30 mm 内側 |
| 部品間非干渉 | `same_side_components_non_overlapping` | 同面（`top`/`bottom`/`both`）の部品同士が ≥ 0.80 mm 分離 |
| 部品・キー非干渉 | `components_disjoint_from_switches` | 全電子部品と全 65 スイッチ穴が ≥ 1.00 mm 分離 |
| Z 軸スタックアップ | `z_stackup_valid`, `z_stackup_total_height_proven` | MX 5.0 mm 座面、下部電池キャビティ、BLE Micro Pro 高さの余裕成立（パラメトリック定理 `valid_stackup_total_height_safe` 適用） |
| マトリクス整合 | `matrix_bounds_valid`, `matrix_cells_unique`, `key_refs_unique` | 全 65 キーが 10×8 範囲内で重複なく単射、リファレンス名一意 |
| MCU ピン整合 | `mcu_pins_valid_and_unique` | BLE Micro Pro の 25 ピン割当が `1..26` の範囲内で重複ゼロ |
| 電気定格 | `electrical_ratings_safe` | 2×AAA 最大 3.2V ≤ BAT 定格 3.3V、LED 電流が 5〜25 mA の安全範囲内 |

- **証明書ゲート付きエクスポート**:
  `JsonExport.renderVerifiedJson` は `VerifiedDesign` 型の証明項を引数に要求するため、**定理が 1 つでも壊れると `lake build` が失敗し、`spec/dboard_alice15.verified.json` を更新できません。**

### Tier 2：ドメインツールによる実形状・物理検証
1. **atopile（`ecad/`）**:
   - `ecad/sync_from_spec.py` が `spec/dboard_alice15.verified.json` から `ecad/elec/src/matrix_generated.ato` を生成。
   - `ato --non-interactive build` で回路接続の妥当性検証・物理単位アサーション（電池最大電圧・LED 電流公差範囲）・137 部品 BOM・KiCad ネットリスト生成を実行。
2. **build123d / OpenCASCADE（`mcad/`）**:
   - `mcad/generate_cad.py` が同じ `spec/dboard_alice15.verified.json` から、コーナーフィレットや M3 ネジ穴を含む実 B-Rep 3D ソリッドを生成。
   - OpenCASCADE のブーリアン積体積（`solid_a & solid_b`）で 20 組の 3D 実形状干渉チェックを実行し、交差体積 `> 0.001 mm³` で即座に失敗させます。

---

## 3. 座標系・回転符号の規約（重要）

KiCad と一般 CAD（build123d / STEP / DXF）は Y 軸の向きが逆です。本リポジトリでは以下の規約で統一しています。

| 項目 | 既存 KiCad PCB | 新パイプライン（Lean 4 / JSON / build123d） |
|---|---|---|
| **Y 軸** | 下向き正（上端 `-131.28`, 下端 `-13.04`） | **上向き正**（`y_cad = -y_kicad`、上端 `+131.28`, 下端 `+13.04`） |
| **回転角** | 画面上 CCW 正（`15°` / `345°`） | **数学標準 CCW 正**（右手側 `+15°`、左手側 `-15°`） |
| **多角形巻き順** | — | **CCW（反時計回り）**、符号付き面積 > 0 |
| **Z 軸原点** | — | ボトムプレート底面 `Z = 0.0 mm`、上向き正（総高 `28.60 mm`） |

> **注意**: 座標系変換時に回転符号を誤ると、右手分割スペースバー（`SW6`, 2.75U）と上隣キー（`SW7`）が `-5.194 mm` 衝突します。変換スクリプトや新規キー追加時は必ず Lean 4 の SAT 証明を通過させてください。

---

## 4. 既知の制約・今後の拡張ポイント

- **既存 KiCad 独自フットプリント**: `discord_original:*` および `dboard_logo:*` の `.pretty` ライブラリ自体は元リポジトリに同梱されていません。今後 KiCad 9+ で新規レイアウトをフル生成する場合は、既存 `.kicad_pcb` からフットプリントを `.pretty` としてエクスポートして `ecad/elec/footprints/` へ配置すると完全自給自足になります。
- **ケース詳細機構**: 現在の `mcad/generate_cad.py` はアクリル積層ベースの基本構造（ボトム／ウォール／プレート／ベゼル）を生成します。USB-C ポート開口、電源スライドスイッチ（`K1`）用の側面切欠き、チルト脚、トップマウント用プレートタブは今後の設計イテレーションで追加予定です。
- **ファームウェア自動生成**: `spec/dboard_alice15.verified.json` には全 65 キーの `(row, col)` と MCU ピン番号が含まれているため、ZMK / QMK / BLE Micro Pro 用のピン定義・キーマップ雛形も同じ JSON から自動生成可能です。
