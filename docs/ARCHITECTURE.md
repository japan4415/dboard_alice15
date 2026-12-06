# アーキテクチャ設計（Lean 4 × atopile × ZMK × build123d — ver.3）

本ドキュメントでは、`dboard_alice15` ver.3（`MDBT50Q-1MV2` オンボード JLCPCB PCBA・USB-C ＆ 薄型 LiPo 無線・薄型 3D プリントガスケットケース・ZMK / ZMK Studio）における **2 段階検証アーキテクチャ**、**SSOT 設計**、および **RF Keep-out・スタックアップ・ファームウェア生成仕様** を定義します。

---

## 1. 設計方針

1. **SSOT による ECAD / Firmware / MCAD の完全連動**: すべての座標・角度・RF Keep-out・ガスケット寸法・`MDBT50Q-1MV2` パッド＆ZMK GPIO 割当を `formal/DboardAlice15/Spec.lean` に集約し、Lean 4 の形式証明（幾何/RF/基本電気 18 定理＋回路レビューチェックリスト Sec 2–9 の 13 定理＝計 31 定理）を通過した場合のみ `spec/dboard_alice15.verified.json` を出力します。
2. **オンボード PCBA（`MDBT50Q-1MV2`）と技適対応**:
   - 技適取得済みの `Raytac MDBT50Q-1MV2`（`15.5 × 10.5 × 2.05 mm`）を基板左側（`(-28.0, 98.0)`、アンテナ端を左外周向き）に直載せすることで、Pro Micro + ヘッダ（`8.5 mm`）を廃し、トップケースを `7.50 mm` まで薄型化しました。
   - モジュール先端の **BLE アンテナ Keep-out 領域（`5.5 × 14.5 mm`）** に対し、Lean 4 で他部品・スイッチ侵入禁止を証明し、さらに OpenCASCADE 3D で別体金属/FR4 スイッチプレート・薄型 LiPo がアンテナ直上／直下に入らないことも検証しています。
   - ZMK 設定では技適認証範囲内の `CONFIG_BT_CTLR_TX_PWR_0=y`（0 dBm）を明示指定しています。

---

## 2. 2 段階検証モデル（Tier 1 / Tier 2）

### Tier 1：Lean 4 による形式検証（全 31 定理・`sorry` ゼロ）

#### 1-A. 幾何・RF Keep-out・スタックアップ・基本電気定理（`Proofs.lean`：18 定理）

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

#### 1-B. Schemalyzer 回路図レビューチェックリスト（セクション 2〜9）形式証明（`SchematicChecklist.lean`：13 定理）

| チェックリスト章 | 定理名 | 保証内容 |
|---|---|---|
| **Sec 2 電源設計** | `sec2_input_protection_and_budget`, `sec2_ldo_regulation_dropout_thermal`, `sec2_decoupling_and_bulk_caps_present` | 500 mA PTC 保護・USB 500 mA 予算内、AP2112K-3.3 の精度 ±1.5%・負荷余裕 ≥ 20%・最低 LiPo 3.5V/USB 4.75V（PTC+SS14 降下込）でのドロップアウト余裕・最悪熱計算（`Tj ≤ 125°C`）、全レールデカップリング＆USB ホットプラグ総容量 ≤ 10 µF（9.4 µF） |
| **Sec 3 信号品質** | `sec3_signal_integrity_valid` | USB 差動 90 Ω 仕様・ADC 分圧（≤ 3.1 V）＆100 nF フィルタ・3 状態出力 `MCP73831.STAT` の 1 kΩ 終端（CC 5.1 kΩ・LED 電流 1–4 mA は `atopile`＋`NetlistErc.lean` で検証） |
| **Sec 4 部品定格・ディレーティング** | `sec4_all_resistors_power_derated`, `sec4_all_capacitors_derated_and_dielectric`, `sec4_active_semiconductors_safe` | 全 9 抵抗 ≤ 定格電力 50%、全 7 MLCC 耐圧 ≥ 印加電圧の 2 倍かつ X5R/X7R/C0G（Y5V 禁止）、全アクティブ半導体・ダイオードの絶対最大定格余裕 |
| **Sec 5 MCU 周辺** | `sec5_mcu_reset_rc_and_pins_valid` | `P0.18/nRESET` 外部 10 kΩ プルアップ＋100 nF RC フィルタ（実効 τ ≈ 0.57 ms）・31 パッド＆ZMK GPIO 無衝突（SWD / USB 配線は `NetlistErc.lean` で検証） |
| **Sec 6 保護回路** | `sec6_esd_and_protection_valid` | USB-C 向け `USBLC6-2SC6` ESD 保護（ライン容量 ≤ 5 pF）・500 mA PTC 過電流・`AO3401A` 逆流防止 P-MOSFET |
| **Sec 7 テスト・デバッグ** | `sec7_required_testpoint_coverage_defined` | 主要 5 レール（VBUS/VSYS/VBAT/VDD/VBAT_ADC）＋GND のテスト対象定義・SWD パッド・ステータス LED 定義（実配線は `NetlistErc.lean` で検証） |
| **Sec 8 製造性・BOM** | `sec8_bom_standardization_and_consolidation`, `sec8_single_side_economic_pcba` | 全 16 受動部品（9 R + 7 C）の 0603 統一・同一値 LCSC 統合・全ハンダ実装 SMD 部品の `.top` 片面統一（JLCPCB Economic PCBA 対応） |
| **Sec 9 EMC・RF** | `sec9_emc_and_telec_valid` | BLE アンテナ Keep-out 制約・技適範囲内 TX 電力（0 dBm ≤ 4 dBm）（USB シールド GND は `NetlistErc.lean` で検証） |

### Tier 2：ドメインツール＋Lean 4 実ネットリスト ERC による物理・ファームウェア・3D 検証
1. **atopile（`ecad/`）**: 167 部品（JLCPCB 実在庫・Economic PCBA 照合済 LCSC ID 付き）・106 ネットの BOM・KiCad ネットリスト生成＋5 物理単位アサーション（`i_chg = 100.01 mA`, `i_chg_led = 3.00 mA`, `v_adc_max = 2.80 V`, `i_quiescent = 1.40 µA`, `i_led = 13.02 mA`）。
2. **Lean 4 実ネットリスト ERC 検証器（`formal/NetlistErc.lean`、Sec 2–10・14 ルール）**: `atopile` が出力した実ファイル `ecad/build/default.net` を純 Lean 4 の型付き S 式パーサで直接解析し、未命名/重複ネット・意図しないフローティングピン・6 電源レール全組ショート・PTC 直列配置・全 IC 電源/GND/EN/PROG・USB D+/D- 極性＆ESD＆CC 非短絡＆GND・`AO3401A`/`SS14`/バッテリ SW 経路・3 状態 `STAT` 充電 LED＆ロゴ LED・リセット RC フィルタ・SWD・ADC 分圧・4 レールデカップリング・7 テストポイント・全 65 キーマトリクス＋18 MCU SSOT ピン＋16 受動部品 SSOT 同期＋167 BOM フットプリントを全数検証。
3. **ZMK 生成（`firmware/`）**: `firmware/generate_zmk.py` が `dboard_alice15_v3` ボード定義（`.dts` / `defconfig` / `Kconfig` / `.keymap` / `.conf`）を生成し、65 キー 1:1 整合を検証。
4. **build123d / OpenCASCADE（`mcad/`）**: 33 項目の 3D B-Rep 干渉チェック（RF Keep-out 空間 vs プレート／LiPo／スイッチ、最大たわみ時 LiPo／ハンダピン、片面移設した `J2`/`SW68` vs プレート／トップケース、全 65 キーキャップ＋0.5 mm 横ずれ余裕 vs 密着トップケース、USB-C ＆ 左側面電源 SW アクセス空間を含む）ですべて `0.000000 mm³` を検証。外幅 `369.82 mm`（`< 370 mm` JLC3DP MJF PA12 造形枠対応）・上下ケースとも 2.5 mm 外周シェル＋M3 ボス/ガスケット棚/補強リブ維持で徹底肉抜き済（Bottom `192.64 cm³`・Top `54.14 cm³`、計 `246.78 cm³`、JLC3DP MJF DFM 警告 0）。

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
