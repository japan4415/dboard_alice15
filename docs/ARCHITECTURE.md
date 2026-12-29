# アーキテクチャ設計（Lean 4 × atopile × RMK × build123d — ver.5）

[ver.6 の分割設計](VER6.md)では、ここで定義するキーとスタックアップを共有します。`DboardAlice15.Split` が論理列 0〜4 と 5〜9 でキーを分け、左右それぞれの外形、部品、アンテナ禁止領域を定めます。`verifiedSplit` が幾何条件とキーの復元を検証し、その証明と一体型の証明を受け取ったエクスポータが左右の JSON を生成します。各側の実ネットリストは 74HC595D が 1 個の構成で照合します。

本ドキュメントでは、`dboard_alice15` ver.5（**`Seeed Studio XIAO nRF52840`**＋**`74HC595D` × 2**・片面 Economic PCBA・MJF 肉抜き 3D プリントガスケットケース・**RMK Rust/Vial**）における **2 段階検証アーキテクチャ**、**SSOT 設計**、および **RF Keep-out・スタックアップ・ファームウェア生成仕様** を定義します。

---

## 1. 設計方針

1. **SSOT による ECAD / Firmware / MCAD の完全連動**: すべての座標・角度・RF Keep-out・ガスケット寸法・`XIAO nRF52840` 16 パッド＆`74HC595` 結線仕様を `formal/DboardAlice15/Spec.lean` に集約し、Lean 4 の形式証明（幾何/RF/基本電気 20 定理＋回路レビューチェックリスト Sec 2–9 の 12 定理＝計 32 定理）を通過した場合のみ `spec/dboard_alice15.verified.json` を出力します。
2. **`Seeed Studio XIAO nRF52840`＋`2× 74HC595D` による超シンプル片面 Economic PCBA**:
   - 技適取得済み（`211-220207`）の `XIAO nRF52840`（`17.8 × 21.0 × 5.0 mm`、2.54 mm 端面スルーホール）を基板の背面中央寄り（`(141.9, 132.0)`）に直付けすることで、USB-C / ESD / PTC / 1S LiPo 充電 / 3.3V LDO / リセット SW / UF2 ブートローダーをすべてモジュール側へ集約しました。
   - 端面 11 GPIO のうち `D0..D7`（8 本）をマトリクス行入力、`D8/D9/D10`（SPI 3 本）で JLCPCB Basic `74HC595D` (`C5947`) × 2 個を直列に接続し、10 列（`col0..col9`）を駆動します。U3 の Q2〜Q7 と Q7S は未使用で、各出力を単独のネットにします。
   - U1 は手はんだ、または JLCPCB Economic PCBA（`C17209540`）での実装を選べます。

---

## 2. 2 段階検証モデル（Tier 1 / Tier 2）

### Tier 1：Lean 4 による形式検証（全 32 定理・`sorry` ゼロ）

#### 1-A. 幾何・RF Keep-out・スタックアップ・基本電気定理（`Proofs.lean`：20 定理）

| カテゴリ | 定理名 | 保証内容 |
|---|---|---|
| 外形幾何 | `board_regions_valid` | 基準となる本体と背面の張り出しの凸性、接続位置、重なり、角丸を収める辺長と角度を検査 |
| キー数・スタビ | `key_count_is_65`, `stabilized_key_count_is_5` | 総キー数 = 65、2U 以上スタビライザー搭載キー = 5 |
| プレート穴非干渉 | `plate_cutouts_separated_by_4_3mm` | 全 2,080 組のスイッチ＋スタビライザー穴が ≥ 4.30 mm 分離 |
| キーキャップ非干渉 | `keycaps_separated_by_0_8mm` | 全 2,080 組の回転キーキャップが ≥ 0.80 mm 分離 |
| 外枠内包 | `plate_cutouts_inside_board_by_2_4mm`, `non_key_components_inside_board` | スイッチ穴 ≥ 2.40 mm、全 6 非キー部品 ≥ 0.30 mm 内側 |
| 部品間・キー非干渉 | `same_side_components_non_overlapping`, `components_disjoint_from_switches`, `components_disjoint_from_keycaps` | 同面部品間 ≥ 1.00 mm、スイッチ穴 ≥ 3.00 mm、キーキャップ ≥ 1.00 mm 分離 |
| **BLE RF Keep-out** | `antenna_keepout_clear_of_components`, `antenna_keepout_clear_of_switches` | XIAO アンテナ Keep-out 領域（`10.0 × 4.0 mm`）から全他部品 ≥ 2.00 mm、全スイッチ ≥ 10.00 mm 分離 |
| ガスケット・肉厚 | `gasket_case_spec_valid`, `gasket_stackup_height_proven` | チルト 0〜8°、薄型 LiPo（3.8 mm）＋最大 1.5 mm たわみ余裕、MX 5.0 mm 座面、ガスケット圧縮 3→2 mm、天井余裕 ≥ 3.0 mm（5.6 mm `J2` ＆ 5.0 mm XIAO 収容）、M3 インサート両側肉厚 ≥ 2.0 mm |
| マトリクス整合 | `matrix_bounds_valid`, `matrix_cells_unique`, `key_refs_unique` | 65 キーが **8×10** 範囲内で単射、リファレンス名一意 |
| **XIAO ピン整合** | `mcu_pins_valid_and_unique` | `XIAO nRF52840` の 16 パッド（14 端面＋`BAT+`/`BAT-`）が `1..16` で重複ゼロ、全 11 GPIO も重複ゼロ |
| 電気定格 | `electrical_ratings_safe` | VDD 3.3V が nRF52840＋74HC595 共通定格 `[2.0, 3.6] V` 内、LiPo 充電 ≤ 0.5C、内蔵 ADC 分圧 ≤ 3.1V |

#### 1-B. Schemalyzer 回路図レビューチェックリスト（セクション 2〜9）形式証明（`SchematicChecklist.lean`：12 定理・純 `decide`/`omega`）

| チェックリスト章 | 定理名 | 保証内容 |
|---|---|---|
| **Sec 2 電源設計** | `sec2_power_budget_and_ldo_margin`, `sec2_hc595_current_and_decoupling` | USB 500 mA 予算内（135 mA）、XIAO 3.3V LDO 余裕 ≥ 20%、`74HC595` パッケージ電流 ≤ 70 mA（5 倍余裕）・ピン電流 ≤ 6 mA・各 IC 100 nF デカップリング＋3.3V 1 µF バルク容量 |
| **Sec 3 信号品質** | `sec3_signal_integrity_valid` | `74HC595` `V_OH` − `1N4148W` 1 段降下 > nRF52840 `V_IH`（2.31 V）、XIAO 内蔵分圧 ≤ 3.1 V |
| **Sec 4 部品定格・ディレーティング** | `sec4_parent_devices_valid`, `sec4_all_capacitors_derated_and_dielectric`, `sec4_active_semiconductors_safe` | 主要部品の参照番号と過不足、全 MLCC 耐圧 ≥ 2 倍かつ X5R/X7R/C0G、`1N4148W`・`74HC595D` 絶対最大定格余裕 |
| **Sec 5 MCU・シフタ** | `sec5_mcu_and_shifter_pins_valid` | XIAO 16 パッド＆11 GPIO 無衝突、8×10 マトリクス単射 |
| **Sec 6 保護・安全** | `sec6_protection_and_cutoff_valid` | K1（PCM12SMTR）の品番、電圧・電流定格と充電 ≤ 0.5C |
| **Sec 7 テストポイント** | `sec7_testpoints_defined` | 主要4レールのテスト対象と列8・9用の U3 を確認 |
| **Sec 8 製造性・BOM** | `sec8_bom_standardization_and_consolidation`, `sec8_single_side_economic_pcba` | 全 0603 受動部品の規格統一・LCSC 統合、全ハンダ実装部品の `.top` 片面統一（JLCPCB Economic PCBA 対応） |
| **Sec 9 EMC・RF** | `sec9_emc_and_telec_valid` | XIAO BLE アンテナ Keep-out 制約・技適 `211-220207` 準拠 TX 電力（0 dBm ≤ 4 dBm） |

### Tier 2：ドメインツール＋Lean 4 実ネットリスト ERC による物理・ファームウェア・3D 検証
1. **atopile（`ecad/`）**: 143部品、100ネットの設計用 BOM と KiCad ネットリストを生成します。実装用 BOM は7品番73点です。
2. **Lean 4 実ネットリスト ERC 検証器（`formal/NetlistErc.lean`、Sec 2–10・12 ルール）**: `atopile` が出力した実ファイル `ecad/build/default.net` を純 Lean 4 の型付き S 式パーサで解析し、未命名/重複ネット・意図しないフローティングピン・4 レール間ショート・XIAO 全電源/BAT ピン・バッテリー JST/SW 経路・`74HC595D` × 2 の VCC/GND/MR/OE・SPI デイジーチェーン（`D8`/`D9`/`D10` → `U2` → `U3`）・10 列出力・`U3` の未使用出力7本の独立性・デカップリング容量・5 テストポイント・全 65 キーマトリクス＋8 XIAO 行ピン＋3 コンデンサ SSOT 同期＋143 BOM フットプリントを全数検証。
3. **RMK 生成（`firmware/`）**: `firmware/generate_rmk.py` が `firmware/rmk/`（`Cargo.toml`, `.cargo/config.toml`, `memory.x`, `keyboard.toml`, `vial.json`, `src/main.rs` による `Hc595Matrix` + `MatrixSpiDevice`）を生成し、65 キー 1:1 整合を検証。
4. **build123d / OpenCASCADE（`mcad/`）**: 50 項目の 3D B-Rep 干渉チェック（XIAO `U1`・`74HC595D` `U2`/`U3`・`J2`・`K1`・RF Keep-out 空間 vs プレート／LiPo／スイッチ・5 キー左右 10 か所のスタビライザー開口 vs プレート・最大たわみ時 LiPo／ハンダピン・電池線の通路・全 65 キーキャップの押下と0.5 mm 横ずれ余裕 vs 密着トップケース・USB-C ＆ 電源 SW アクセス空間）ですべて `0.000000 mm³` を検証。外幅 `344.80 mm`（MJF PA12 枠内）・上下ケース徹底肉抜き済（Bottom `185.87 cm³`・Top `51.02 cm³`、計 `236.90 cm³`）。

### K1 のレバーと指の通り道

[PCM12SMTR の寸法図（2ページ）](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5#page=2) と基板の公称位置から、レバー先端は X = −14.40 − 2.60/2 − 1.50 = −17.20 mm です。基板左辺から 0.73 mm 出ていますが、ケース左外面からは 8.27 mm 奥にあります。従来の 9 × 5 mm の穴はレバーを動かせても指の腹が届きません。

上下ケースを同じ丸みのある形状で切り欠きます。切削形状の幅は 22.0 mm、高さは 20.4 mm、角の半径は 9.5 mm です。入口から基板側へ絞り、指先の中心を基板上面より 0.55 mm 下に置くことで、厚さ 2.0 mm の天板を残します。

丸いくぼみが内壁と浅い角度で交わると、端が薄くなり造形時に欠けるおそれがあります。基板側は幅 16 mm、高さ 14 mm、角半径 3 mm の開口にしました。開口の下端は内底面（Z = 0 mm）に合わせ、上下の境界（Z = 11.1 mm）をまたいでいます。完成した上下ケースを個別に検査し、内壁から外側へ 1.5 mm の区間で、開口の位置と断面が設計どおりであることを確認します。

- 指先を直径 18 mm の球と仮定し、側面からの進入、レバーの両端間 1.5 mm、左右各 0.75 mm の押し位置、下方へのたわみ 0〜1.5 mm を含む範囲で干渉を検査します。レバーの幅は 1.3 mm、高さは 0.8 mm、上端は基板上面から 1.2 mm です。
- 指の腹が先端にかかる状態を、球の先端をレバー先端から 0.30 mm 進めた形で近似します。Lean では指先の球が先端の面取り（0.20 mm）を越えてレバー側面に届く条件を検査します。3D 検査では通常時と最大たわみ時のそれぞれで、両端のレバーを左右どちらからも押せるように、押す側の平面と球が面積を持って交わることを確認します。先端だけに触れる配置は不合格です。
- 指先から基板端まで 0.43 mm、下ケースまで最小 0.414 mm、上ケースまで最小 0.416 mm、くぼみからガスケット受けまで2.72 mm を確保しています。
- これらは公称寸法での計算値です。造形と実装のばらつき、指の形や摩擦、必要な操作力は含みません。試作では両方向に指で切り替えられること、ケースを閉じて基板をたわませても引っ掛からないことを確認してください。

### ver.5 の基板と設計仕様の対応

[ver.5 の配列と入稿条件](VER5.md)の図に合わせて、基板左辺を X = −16.47 mm、背面中央の上辺を Y = 143.28 mm に変更しました。`insideBoard` は外接矩形の4頂点すべてが余裕を含めて同一の凸領域に収まることを要求します。これにより、上辺の段差をまたいで基板の外へ出る矩形を除外します。JSON の証明項目は `board_convex_ccw` から `board_regions_valid` に変わりました。

`board_outline` の各頂点は、丸める前の2辺の交点です。Lean が外角と内角を判定して `pcb_radius_mm` を出力します。外角では、矩形の各頂点が隣接2辺の少なくとも片方から半径以上離れることも要求し、角を削る領域を保守的に除外します。内角の丸みは基板の面積を増やすため、build123d で丸めた基板とケース内壁の間隔を別途検査します。プレート、ガスケット、ケースの位置決めには従来の交点を使います。

配置は Lean の `allKeys`（65個）、`nonKeyComponents`（外付けの BAT1 を除く5個）、`pcbPlacements`（73個）で管理します。`pcb_placements_valid` は基板上の143個のリファレンスの一意性を検査します。プレート下のダイオード・コンデンサ・テストポイントはランドを含む外接矩形で扱い、相互、他の表面部品、プレート開口、基板端からそれぞれ 0.50 mm 以上、RF 禁止領域から 2.00 mm 以上離れることを検査します。

配線と銅箔ゾーンは `ecad/dboard_alice15.kicad_pcb` に保存します。`verify_board.py` は外形・厚さ・配置・RF 禁止領域を Lean の出力と照合し、追加した73部品のランドが証明に使った外接矩形に収まることを確認します。さらに、MX/Alps の重複パッドを含む端子形状とネット、銅箔が表裏2層であること、両面の GND 充填、複数端子を持つ GND 以外のネットに配線があることを確認します。U3 の未使用出力や K1 の OFF 側のような単独端子のネットには、配線・ビア・銅箔ゾーンを残せません。各配線の導通とクリアランスは [KiCad の DRC](DEVELOPMENT.md#kicad) で検査します。

---

## 3. 座標系・Z 軸スタックアップ規約（ver.5）

- **平面座標**: Y 上向き正、CCW 正角度。ver.5 の KiCad シート上では `pcbOrigin` を基準に `(70 + x_cad, 220 - y_cad)` mm へ変換し、回転角は維持します。
- **基板ローカル Z 座標（タイピング面基準・5° 傾斜前）**:
  - `Z = -2.5 mm`（前端）〜 `-15.47 mm`（後端）: 5° 傾斜するボトムケース底面（均一 2.5 mm 底厚＋2.2 mm 補強リブ 5 本）
  - `Z = 0.0 mm`: ボトムケース内部キャビティ基準面（リブ上端）
  - `Z = 2.2 .. 6.0 mm`: 裏面薄型 LiPo（`381634` 3.8 mm、最大 1.5 mm たわみ時でも下端 `Z = 0.7 mm > 0`）
  - `Z = 6.0 .. 7.6 mm`: PCB（1.6 mm）
  - `Z = 7.6 .. 13.2 mm`: オンボード部品（`XIAO nRF52840` 上端 `12.6 mm`, `J2` 上端 `13.2 mm`, `74HC595D` 上端 `9.35 mm`, `K1` 上端 `9.6 mm`）
  - `Z = 9.1 .. 11.1 mm`: 下部圧縮ガスケット（2.0 mm）
  - `Z = 11.1 mm`: **上下ケース合わせ面（パーティングライン）** / スイッチプレート底面
  - `Z = 11.1 .. 12.6 mm`: 別体 1.5 mm アルミ 5052 スイッチプレート（左側に K1 用、背面に U1・J2 用の切り欠き）
  - `Z = 12.6 .. 14.6 mm`: 上部圧縮ガスケット（2.0 mm）
  - `Z = 16.6 mm`: 電子回路ベイ天井（`J2` 上端から `3.4 mm`・XIAO 上端から `4.0 mm` 余裕）
  - `Z = 18.6 mm`: トップケース天面（反転して `Z = 0` でサポートレス印刷、厚み `7.50 mm`）
