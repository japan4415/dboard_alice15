# ver.6 完全無線の左右分割版

![左30キーと右35キーを60 mm離して置いた上面図](ver6-layout.png)

[ver.5](VER5.md) の65キーを、座標・回転角・幅・機能を保ったまま左右に分けました。左右の B と Fn、左 2.25U・右 2.75U の Space、右 Shift に隣接する Fn も同じ位置です。キーキャップは [ver.5 の流用表](VER5.md#キーキャップの選び方)に従って選べます。図の色と刻印は機能を示しています。

ケース間の **60 mm** は上面図と組立モデルでの配置例です。左右をつなぐケーブルも固定具もありません。両側でアンテナ禁止領域と数字キーの開口の間に 10 mm を確保するため、最初の配置案から基板とケースの背面の張り出しだけを奥へ 3 mm 延ばしました。

## 製造と組み立て

JLC に依頼するのは**基板とスイッチプレートのみ**です。左右の上下ケースは Bambu Lab A1 で自宅印刷し、ガスケットは粘着付きの PORON から切り出します。

| 部品 | 製造先・用意するもの | 1 台分 |
| --- | --- | --- |
| 基板（厚さ 1.6 mm） | JLCPCB。左右それぞれの [Gerber・ドリルと実装データ](#製造ファイル)を使う | 左右各 1 枚 |
| アルミ製スイッチプレート（厚さ 1.5 mm） | JLCCNC。`mcad/outputs/v6/left/switch_plate.step` と `mcad/outputs/v6/right/switch_plate.step` を使う | 左右各 1 枚 |
| 上下ケース | [Bambu Lab A1 で印刷](#ケースの印刷) | 左右各 2 点、計 4 点 |
| ガスケット | [イノアック L24-350-MT を切り出す](#ガスケットの購入と切り出し) | 左右各 12 枚、計 24 枚 |
| ケース固定用の金具 | M3 ねじと M3 熱圧入インサート | 左右各 7 組、計 14 組 |

### ケースの印刷

[Bambu Lab A1 の最大造形寸法](https://cdn1.bambulab.com/documentation/quick-start-7bbefb9997312/%E3%82%AF%E3%82%A4%E3%83%83%E3%82%AF%E3%82%B9%E3%82%BF%E3%83%BC%E3%83%88%20-%20A1.pdf#page=22)は 256 × 256 × 256 mm です。[一括生成](#再生成と検査)後、`mcad/outputs/v6/` にある次の STL を Bambu Studio で **倍率 100% のまま、1 パーツずつ**プレート中央に配置します。左右でファイル名が同じなので、読み込むときはフォルダ名も確認してください。

| パーツ | 印刷用 STL | 幅 × 奥行 × 高さ（mm） | ベッドに接する面 |
| --- | --- | --- | --- |
| 左上 | `left/top_case_print.stl` | 177.47 × 151.24 × 7.50 | 天面 |
| 左下 | `left/bottom_case_print.stl` | 177.47 × 153.00 × 26.73 | 底面 |
| 右上 | `right/top_case_print.stl` | 187.33 × 151.20 × 7.50 | 天面 |
| 右下 | `right/bottom_case_print.stl` | 187.33 × 152.96 × 26.73 | 底面 |

STL は表の向きで出力済みです。上ケースは天面が下、下ケースは机に置く面が下です。5° の傾斜は下ケースの形状に含まれます。外周に幅 5 mm のブリムを付けても 4 点とも個別に収まり、追加の分割や縮小は不要です。

現行形状は MJF 造形を想定した設計で、A1 での印刷は未検証です。スライス後のプレビューで USB-C・K1 開口とガスケット受けの張り出しを確認します。下ケースの外周壁の内側は肉抜きしてあるため、サポートを使う場合は印刷後に取り出せるかも確認してください。まず片側の上下を印刷し、反り、合わせ面、M3 インサート穴、プレートの収まりを確認してから反対側に進みます。

### ガスケットの購入と切り出し

**イノアック L24-350-MT**（黒、粘着テープ付き、厚さ 3 mm × 幅 50 mm × 長さ 1 m）を 1 巻用意します。[ヨドバシ.com の購入ページ](https://www.yodobashi.com/product/100000001004002496/)では、2026 年 12 月 30 日の確認時点で税込 783 円、送料無料でした。PORON は SlimFlex に名称変更されています。[アズワンの製品情報](https://axel.as-1.co.jp/asone/d/62-2522-30/)で型番と JAN コード `4905564807057` を照合できます。

[メーカーの L-24 物性表](https://www.slimflex.jp/slimflex/product/l-24/)ではソフトタイプで、25% 圧縮荷重の代表値は 0.046 MPa です。ver.6 では各ガスケットを **3 mm から 2 mm に圧縮**する設計です。設計上の圧縮率は約 33% なので、25% での値から実際の押し心地は確定できません。初回は端材の剝離紙をはがし、粘着層を含む厚さを確認してください。

1. 剝離紙を付けたまま、ロールの端から長さ 35 mm を切り、**50 × 35 mm** の長方形を取ります。
2. 50 mm の辺を 16 mm ずつに分け、**16 × 35 mm** の短冊を 3 本作ります。幅 2 mm が余ります。
3. 各短冊の 35 mm の辺に、同じ端から 3.5 mm 間隔で 9 か所の印を付けます。金属定規を当て、スポンジを押しつぶさずにカッターで切ります。**16 × 3.5 mm、厚さ 3 mm** のガスケットが 1 本から 10 枚、計 30 枚取れます。24 枚を使い、6 枚を予備にします。

### 取り付けと仮組み

1. 上ケースの内側に M3 熱圧入インサートを片側 7 個取り付けます。下穴の設計寸法は直径 4.2 mm、深さ 5.5 mm の止まり穴です。使用するインサートの推奨下穴と造形後の穴径を照合し、ねじの先端が穴の底に当たらない長さを選びます。
2. プレート外周のタブは片側 6 か所です。各タブを上下から 1 枚ずつ挟むよう、剝離紙を付けたまま上下ケースの受けに仮置きします。
3. **貼り付け位置**は、受け（19 × 4.5 mm）の長辺に沿って 16 mm の辺を合わせ、両端に各 1.5 mm、基板側に 0.25 mm、外壁側に 0.75 mm を空けるのが設計上の目安です。外壁に寄せ切るとタブからはみ出します。上下ともタブに全面が当たる位置を確認し、剝離紙をはがして粘着面をケース側に貼ります。
4. 電池線は左側では左奥、右側では右奥の斜辺を回し、両方とも J2 の手前から挿します。電池線の挟み込みやガスケットのずれがないことを確認し、下ケース側から M3 ねじ 7 本を少しずつ均等に締めます。合わせ面が閉じ、プレートがケースに直接当たっていないことを確認します。

## 接続と電源

| 項目 | 左手側（V6 L） | 右手側（V6 R） |
| --- | --- | --- |
| 役割 | 両側の入力をまとめ、PC に BLE または USB で送信 | 左手側へ BLE で送信 |
| USB-C | キーボード接続・充電・書き込み | 充電・書き込み |
| 電源スイッチ K1 | 左外側 | 左側面、両手の間 |
| キー数 / 論理列 | 30 / 0〜4 | 35 / 5〜9 |
| 基板外形の設計寸法 | 159.47 × 133.24 mm | 169.33 × 133.20 mm |
| 机上の組立外形（キーキャップを除く） | 177.47 × 153.66 × 34.20 mm | 187.33 × 153.62 × 34.20 mm |
| 基板上の全フットプリント | 71 | 81 |
| 片面 PCBA | 7 品番 36 点 | 7 品番 41 点 |

左右に XIAO nRF52840、74HC595D、PCM12SMTR、JST-PH 2 極を各 1 個載せます。電池は各側に 381634（1S、250 mAh）を 1 個想定しています。J2 は 1 番が GND、2 番が電池のプラスです。K1 は電池と XIAO の間を切り離すため、USB 接続中は K1 を切っても基板に給電されます。電池を充電するときは K1 を入れます。

各側は 8 行 × 5 列で、D0〜D7 をプルダウン入力、D8 を SCK、D9 をラッチ、D10 を MOSI に使います。列は Q0〜Q4 に対応します。右側は列番号 0〜4 を送信し、左側の受信処理だけが 5 を加えます。これで RMK と Vial からは従来の 8 行 × 10 列・2 レイヤーに見えます。Vial の画面とロック解除キー（Esc と Backspace）の座標は、この復元した配列から生成します。

## 再生成と検査

設計の起点は [Spec.lean の Split 名前空間](../formal/DboardAlice15/Spec.lean)です。左右に振り分けたキーを戻すと元の65キーと完全に一致することを Lean で検証します。座標は両側で共通の設計原点を使い、図と組立モデルを作るときだけ左右の間隔を加えます。

[開発環境](DEVELOPMENT.md)に加え、全検査には KiCad 9 の `kicad-cli`、Rust、Arm GNU Toolchain の `arm-none-eabi-gcc` と `arm-none-eabi-objcopy`、libclang が必要です。リポジトリのルートで実行します。

```bash
rustup target add thumbv7em-none-eabihf
cargo install --locked cargo-hex-to-uf2 --version 0.1.2
BUILD_SPLIT_FIRMWARE=1 ./scripts/verify_all.sh
uv run .venv/bin/python ecad/verify_board.py --split --require-drc
./firmware/split/build_uf2.sh
```

通常の `./scripts/verify_all.sh` でも ver.5 と ver.6 の両方を生成・検査します。環境変数を省くと ARM 向けコンパイルはスキップします。KiCad が見つからない場合も DRC を省略するため、入稿前は上記の `--require-drc` で確認します。

| 種類 | パス |
| --- | --- |
| Lean 出力 | `spec/v6-left.verified.json`、`spec/v6-right.verified.json` |
| atopile | `ecad/elec/src/split_board.ato.in` から `v6_left_generated.ato`、`v6_right_generated.ato` を生成 |
| KiCad 9 | [左](../ecad/v6_left.kicad_pro)・[右](../ecad/v6_right.kicad_pro)のプロジェクトと同名の `.kicad_pcb` |
| RMK 0.9.0 | [左右共通の処理](../firmware/split/src/lib.rs)、`firmware/generate_split.py` が生成する `src/layout.rs` と `vial.json` |
| 組立確認 | `mcad/outputs/v6/pair.glb` と `pair.step` はキーキャップの簡易形状付き。各側の `full_assembly.step` は内部確認用 |
| ケースとプレート | `mcad/outputs/v6/{left,right}/` の `top_case.step`、`bottom_case.step`、`*_print.stl`、`switch_plate.step`、`switch_plate.dxf` |

### ファームウェアの対象

[RMK の nRF52840 分割版サンプル](https://github.com/rmk-rs/rmk/tree/a917b60a1f5d4fac50eca474635c774b13a13ebb/examples/use_rust/nrf52840_ble_split)を基に、左右の起動処理と 74HC595D の走査を実装しました。[MIT ライセンス](../firmware/split/LICENSE-RMK)を同梱しています。

`build_uf2.sh` は `firmware/split/target/thumbv7em-none-eabihf/release/` に `alice15-v6-left.uf2` と `alice15-v6-right.uf2` を出力します。自動書き込みは行いません。

**書き込み前に左右それぞれのブートローダーとメモリ配置を確認してください。** [memory.x](../firmware/split/memory.x) は Adafruit nRF52 ブートローダーで MBR のみを残し、アプリを `0x1000` から配置する構成です。`0xE0000` から 32 KiB を RMK 保存領域に割り当てています。SoftDevice が残る個体や開始位置が不明な個体にはこの UF2 を書き込まないでください。参考資料は [RMK の書き込み手順](https://rmk.rs/docs/user_guide/flash_firmware)と [Adafruit の UF2 の説明](https://github.com/adafruit/Adafruit_nRF52_Bootloader#making-your-own-uf2)です。

### 製造ファイル

JLCPCB に送る基板のデータは、左右別に生成・検査します。

```bash
for hand in left right; do
    uv run ecad/generate_jlcpcb.py --hand "$hand"
    uv run ecad/generate_jlcpcb.py --hand "$hand" --check-only
done
```

`ecad/build/jlcpcb-v6_left/` と `ecad/build/jlcpcb-v6_right/` に Gerber・ドリルを含む ZIP、BOM.csv、CPL.csv、verification.json を別々に出力します。引数なしでは ver.5 を対象にします。**同じ側の ZIP・BOM・CPL を一組で扱ってください。** 左右とも表面実装のみで、キースイッチは手はんだです。部品番号、端子名、版の印刷は表面にまとめています。

## 検証の範囲

- 左右とも実ネットリストの ERC 12 項目を通過し、KiCad 9.0.8 で DRC 違反・未接続は各 0 件でした。基板端から銅箔までの距離は K1 で 0.54 mm、U1 で 2.66 mm、U1 の 7 番パッドとアンテナ禁止領域の間隔は 0.13 mm です。Gerber、ドリル、部品表、実装座標は出力後に読み戻して照合しました。
- CAD でスイッチとスタビライザーの開口、キーの押し込み、USB プラグ、K1 の操作空間、電池と配線、ガスケット可動時の干渉を検査しました。プレートの開口から外周までの最小幅は左 2.43 mm、右 2.84 mm です。
- 直線と円弧の接続では接線方向の差が 0.05° 未満であることを検査します。分岐、ビア、同じパッド内で終わる直線同士は対象外です。組立モデルでは全ガスケットの両面が支えられることを確認し、出力後の STEP も読み戻して左右各 12 枚を確認します。
- 現物での組み付け、電池の極性と配線の取り回し、充電、左右のペアリング・再接続、全キーの同時入力、PC との BLE / USB 接続、Vial は試作時の確認項目です。電池残量の実測機能は未実装です。RMK の `Hc595Matrix` は待機時も繰り返し走査するため、連続使用時間は実測が必要です。
- 製造各社の部品照合・実装プレビュー・加工可否・見積もりは未確認です。ver.5 の見積もりやカートには反映していません。
