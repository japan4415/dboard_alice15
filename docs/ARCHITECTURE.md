# アーキテクチャ設計（Lean 4 × atopile × ZMK × build123d — ver.3）

本ドキュメントでは、`dboard_alice15` ver.3（`MDBT50Q-1MV2` オンボード JLCPCB PCBA・USB-C ＆ 薄型 LiPo 無線・薄型 3D プリントガスケットケース・ZMK / ZMK Studio）における **2 段階検証アーキテクチャ**、**SSOT 設計**、および **RF Keep-out・スタックアップ・ファームウェア生成仕様** を定義します。

---

## 1. 設計方針

1. **SSOT による ECAD / Firmware / MCAD の完全連動**: すべての座標・角度・RF Keep-out・ガスケット寸法・`MDBT50Q-1MV2` パッド＆ZMK GPIO 割当を `formal/DboardAlice15/Spec.lean` に集約し、Lean 4 の形式証明（18 定理）を通過した場合のみ `spec/dboard_alice15.verified.json` を出力します。
2. **オンボード PCBA（`MDBT50Q-1MV2`）と技適対応**:
   - 技適取得済みの `Raytac MDBT50Q-1MV2`（`15.5 × 10.5 × 2.05 mm`）を基板左側（`(-28.0, 98.0)`、アンテナ端を左外周向き）に直載せすることで、Pro Micro + ヘッダ（`8.5 mm`）を廃し、トップケースを `7.50 mm` まで薄型化しました。
   - モジュール先端の **BLE アンテナ Keep-out 領域（`5.5 × 14.5 mm`）** に対し、Lean 4 で他部品・スイッチ侵入禁止を証明し、さらに OpenCASCADE 3D で別体金属/FR4 スイッチプレート・薄型 LiPo がアンテナ直上／直下に入らないことも検証しています。
   - ZMK 設定では技適認証範囲内の `CONFIG_BT_CTLR_TX_PWR_0=y`（0 dBm）を明示指定しています。

---

## 2. 2 段階検証モデル（Tier 1 / Tier 2）

### Tier 1：Lean 4 による形式検証（全 18 定理・`sorry` ゼロ）

| カテゴリ | 定理名 | 保証内容 |
|---|---|---|
| 外形幾何 | `board_outline_is_convex_ccw` | 基板外枠 6 角形が厳密に凸かつ CCW 巻き |
| キー数・スタビ | `key_count_is_65`, `stabilized_key_count_is_5` | 総キー数 = 65、2U 以上スタビライザー搭載キー = 5 |
| プレート穴非干渉 | `plate_cutouts_separated_by_4_3mm` | 全 2,080 組のスイッチ＋スタビライザー穴が ≥ 4.30 mm 分離 |
| キーキャップ非干渉 | `keycaps_separated_by_0_8mm` | 全 2,080 組の回転キーキャップが ≥ 0.80 mm 分離 |
| 外枠内包 | `plate_cutouts_inside_board_by_2_4mm`, `non_key_components_inside_board` | スイッチ穴 ≥ 2.40 mm、全 11 PCBA 部品 ≥ 0.30 mm 内側 |
| 部品間・キー非干渉 | `same_side_components_non_overlapping`, `components_disjoint_from_switches`, `components_disjoint_from_keycaps` | 同面部品間 ≥ 1.00 mm、スイッチ穴 ≥ 3.00 mm、キーキャップ ≥ 1.00 mm 分離 |
| **BLE RF Keep-out** | `antenna_keepout_clear_of_components`, `antenna_keepout_clear_of_switches` | `MDBT50Q` アンテナ Keep-out 領域から全他部品（裏面 LiPo・SWD 含む）≥ 2.00 mm、全スイッチ ≥ 10.00 mm 分離 |
| ガスケット・肉厚 | `gasket_case_spec_valid`, `gasket_stackup_height_proven` | チルト 0〜8°、薄型 LiPo（3.8 mm）＋最大 1.5 mm たわみ余裕、MX 5.0 mm 座面、ガスケット圧縮 3→2 mm、天井余裕 ≥ 3.0 mm、M3 インサート肉厚 ≥ 2.0 mm |
| マトリクス整合 | `matrix_bounds_valid`, `matrix_cells_unique`, `key_refs_unique` | 65 キーが 10×8 範囲内で単射、リファレンス名一意 |
| **nRF52840 ピン整合** | `mcu_pins_valid_and_unique` | `MDBT50Q-1MV2` の 31 パッドが `1..61` で重複ゼロ、ZMK の `(gpio0/gpio1, pin)` も重複ゼロ |
| 電気定格 | `electrical_ratings_safe` | VDD 3.3V 定格内、LiPo 充電 ≤ 0.5C（100 mA / 250 mAh）、ADC 分圧 4.2V 時 ≤ 3.1V、LED 5〜20 mA |

### Tier 2：ドメインツールによる物理・ファームウェア・3D 実形状検証
1. **atopile（`ecad/`）**: 154 部品（LCSC ID 付き）の BOM・KiCad ネットリスト生成＋4 物理単位アサーション（`i_chg = 100.01 mA`, `v_adc_max = 2.99 V`, `i_quiescent = 1.50 µA`, `i_led = 13.02 mA`）。
2. **ZMK 生成（`firmware/`）**: `firmware/generate_zmk.py` が `dboard_alice15_v3` ボード定義（`.dts` / `defconfig` / `Kconfig` / `.keymap` / `.conf`）を生成し、65 キー 1:1 整合を検証。
3. **build123d / OpenCASCADE（`mcad/`）**: 29 項目の 3D B-Rep 干渉チェック（RF Keep-out 空間 vs プレート／LiPo／スイッチ、最大たわみ時 LiPo／ハンダピン、全 65 キーキャップ＋0.5 mm 横ずれ余裕 vs 密着トップケース、USB-C ＆ 左側面電源 SW アクセス空間を含む）ですべて `0.000000 mm³` を検証。

---

## 3. 座標系・Z 軸スタックアップ規約（ver.3）

- **平面座標**: Y 上向き正、CCW 正角度（既存 KiCad からは `y_cad = -y_kicad` 変換）。
- **基板ローカル Z 座標（タイピング面基準・5° 傾斜前）**:
  - `Z = -3.0 mm`（前端）〜 `-15.3 mm`（後端）: 5° 傾斜するボトムケース底面（机接地面）
  - `Z = 0.0 mm`: ボトムケース内部キャビティ底面
  - `Z = 2.2 .. 6.0 mm`: 裏面薄型 LiPo（`381634` 3.8 mm、最大 1.5 mm たわみ時でも下端 `Z = 0.7 mm > 0`）
  - `Z = 6.0 .. 7.6 mm`: PCB（1.6 mm）
  - `Z = 7.6 .. 10.8 mm`: オンボード部品（`MDBT50Q-1MV2` 上端 `9.65 mm`, USB-C `10.8 mm`, `K1` `9.6 mm`）
  - `Z = 9.1 .. 11.1 mm`: 下部圧縮ガスケット（2.0 mm）
  - `Z = 11.1 mm`: **上下ケース合わせ面（パーティングライン）** / スイッチプレート底面
  - `Z = 11.1 .. 12.6 mm`: 別体スイッチプレート（1.5 mm、左上 RF Keep-out 開放ノッチ付き）
  - `Z = 12.6 .. 14.6 mm`: 上部圧縮ガスケット（2.0 mm）
  - `Z = 16.6 mm`: 電子回路ベイ天井（USB-C 上端から `5.8 mm` 余裕）
  - `Z = 18.6 mm`: トップケース天面（反転して `Z = 0` でサポートレス印刷、厚み `7.50 mm`）
