# ver.5 を JLCPCB の片面 PCBA に出す

[ver.5 の入稿条件](VER5.md)を参照してください。以前の見積もりで使用した BOM・CPL・Gerber は再利用せず、同じリビジョンから生成した3ファイルを揃えます。

## 入稿する3ファイル

発注データは `ecad/build/jlcpcb/` に生成します。配布用の一式を受け取った場合は、外側の ZIP を一度展開してください。

| JLCPCB の入力欄 | ファイル | 内容 |
| --- | --- | --- |
| PCB | `dboard_alice15_v5-Gerber.zip` | この ZIP は展開せずに入稿。Gerber 7ファイルとドリル2ファイルを収録 |
| BOM | `BOM.csv` | 7品番、1枚あたり73点。LCSC Part # で照合 |
| CPL / Pick & Place | `CPL.csv` | 同じ73点。すべて Top、単位 mm、反時計回りが正 |

**設定は FR-4、2層、厚さ 1.6 mm、Single PCB、Economic PCBA、Top の片面実装です。** 外形中心線の外接寸法は 326.80 × 130.24 mm です。長辺が [Economic PCBA のパネル上限](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)を超えるため、単板として入稿します。親基板の端面めっきは不要です。ビアは両面ともレジストで覆います。

ルートの `gbr/` は ver.1 用です。`ecad/build/default.csv` は全143点を収録した設計用の部品表で、LCSC 欄にはメーカー型番が入ります。発注用 CSV からは手はんだの MX/Alps スイッチ65個と基板上のテストパッド5個を除外します。電池 BAT1 は別途用意します。

## 実装部品と向き

2026年12月29日（日本時間）に JLCPCB の部品ページで全7品番の Economic 対応と表示在庫を確認しました。在庫は変動します。見積もり時に実装枚数分と予備数が確保できるか、部品の自動置換がないかを再確認してください。

| 参照番号 | 個数/枚 | 型番 | JLCPCB | 確認時の表示在庫 |
| --- | ---: | --- | --- | ---: |
| D1〜D60、D63〜D67 | 65 | 1N4148W | [C81598](https://jlcpcb.com/partdetail/C81598) | 2,554,666 |
| U2、U3 | 2 | 74HC595D,118 | [C5947](https://jlcpcb.com/partdetail/C5947) | 406,308 |
| U1 | 1 | Seeed XIAO nRF52840 / 102010448 | [C17209540](https://jlcpcb.com/partdetail/Seeed-102010448/C17209540) | 395 |
| K1 | 1 | C&K PCM12SMTR | [C221841](https://jlcpcb.com/partdetail/ck-PCM12SMTR/C221841) | 4,548 |
| J2 | 1 | XY-S2B-PH-SM4-TB | [C54582899](https://jlcpcb.com/partdetail/XYECONN-1x2P_2mm_PH/C54582899) | 229 |
| C1、C2 | 2 | CC0603KRX7R9BB104 | [C14663](https://jlcpcb.com/partdetail/C14663) | 34,698,377 |
| C3 | 1 | CL10A105KB8NNNC | [C15849](https://jlcpcb.com/partdetail/C15849) | 11,459,170 |

**K1 は C221841 を指定します。** J2 の正極と U1 の BAT+ 間にあるため、[旧品 MSK12C02 の定格 50 mA](https://datasheet.lcsc.com/datasheet/pdf/5162155576bfd231c35aa9a893d25c8c.pdf?productCode=C431540#page=4)では設計上の最大充電電流 100 mA をカバーできません。[PCM12SMTR の定格と推奨ランド](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5)は DC 6 V・300 mA、端子間隔 3.0 / 1.5 mm、位置決め穴は径 0.9 mm、間隔 3.0 mm です。既存の PCM12 用ランドを維持しています。Lean の回路チェックで品番、電池満充電時の 4.2 V、充電時の 100 mA、負荷ピークの 35 mA を照合します。

### 発注確定前に配置プレビューで見る箇所

CPL は Gerber と同じ絶対原点です。上向きが正なので Y は負です。座標を個別に移動したり、部品ごとに回転補正を重ねたりせず、まず JLCPCB の表示と次の向きを照合してください。回転の基準は各部品ページの PCB Footprint/Symbol の端子配置です。

- **U1** は 0°、USB-C が中央の張り出しの上辺向きです。両側の14端子に加え、裏面の BAT+ と BAT−（親基板の15・16番）の実装を確認します。アンテナ下への製造番号の追加を避けます。7番パッドは RF 禁止領域との間隔を 0.13 mm 確保するため標準より 0.25 mm 短く、試作で接合状態の確認が必要です。
- **U2・U3** は 270°、1番が左上、8番が左下です。**K1** は 270°、レバーは左側、1番端子は右上です。KiCad の配置角 0° に対し、部品ライブラリの基準が90°異なります。
- **J2** は 0°、差し込み口は図の下向き、左が1番 GND、右が2番 VBAT+ です。電池ケーブルの極性を接続前に確認します。
- **D1〜D60・D63〜D67** は各キーに合わせて 345°、0°、15°。帯のあるカソードを各部品のローカル左側に合わせます。
- 基板外形、長辺の向き、スイッチ穴、K1 の位置決め穴、USB-C とレバーの張り出しを確認します。製造用の穴や捨て基板の追加を提案された場合は、部品や穴と干渉しないか確認します。
- [基板の両面図](VER5.md#基板の表面と配線)と照合し、文字と波模様が表面だけにあることを確認します。裏面に製造番号などの印字が追加されないかも確認してください。

## 生成と再検証

KiCad 9 の `kicad-cli` とリポジトリの開発環境を用意し、ルートで実行します。入稿データの生成には DRC が必須です。生成または検査に失敗した場合は、以前の出力を使わず原因を解消して再生成します。

```sh
uv run ./scripts/verify_all.sh
uv run ecad/generate_jlcpcb.py
uv run ecad/generate_jlcpcb.py --check-only
uv run --with gerbonara==1.6.3 --with sexpdata==1.0.2 python -m unittest discover -s ecad -v
```

- KiCad 9.0.2 で全143点の配置、ネットリストと実基板の整合、DRC 違反0件、未接続0件を確認しました。KiCad の実装座標出力と基板の座標・角度を突き合わせ、品番別に補正した CPL と BOM を再読込します。
- ZIP には両面銅箔（GTL/GBL）、両面レジスト（GTS/GBS）、表面シルク（GTO）、表面ペースト（GTP）、外形（GM1）と、めっき有無で分けた Excellon（PTH/NPTH、mm、絶対座標）を収録します。裏面シルク（GBO）は出力しません。基板やフットプリントに `B.SilkS` の図形や文字が残っている場合は、生成前の検査で停止します。
- KiCad 上で部品番号143点の表示と、端子名・極性・基板名・版番号など11か所の表記を確認します。GTO では各文字列の中心から文字高以内に、指定の線幅で描いた線分の中点があるかを検査します。個々の文字の形や一部の線の欠けはプレビューで確認してください。
- 実ネットリストの ERC-5 では K1 の型番とランドを確認し、2番端子が J2 の正極だけに接続され、3番端子が単独であることを検査します。1番端子は U1 の BAT+ と同じネットです。
- 外形（GM1）は直線10本と円弧10本です。入稿前に[外角8か所の R2.5 mm と内角2か所の R1.5 mm](VER5.md#基板の表面と配線)を確認してください。KiCad の `Edge.Cuts` は Lean の頂点と半径から計算した接点・円弧の中点と照合します。
- Gerbonara で ZIP を読み戻し、外形、直線配線973本の端点と幅、両面の GND ベタ、パッド・レジスト・ペースト開口の中心と外接寸法、穴位置と径を基板と照合します。角丸の開口は四隅の位置と半径も照合し、±15° の取り違えを検出します。ペースト開口195個、めっき穴497個（ビア237個を含む）、非めっき穴217個です。
- 外形の円弧、円弧配線587本、表面の模様840本は、Gerber の中心座標と回転方向から弧の中点を求め、両端・中点・線幅を照合します。表面のテストポイント5個の輪と U1 の1番ピンの印は、模様とは別に照合します。配線のテストでは分岐とビアを除く接続点で、接線方向のずれが0.05°未満であることを確認します。
- `verification.json` には穴径ごとの個数、部品数、基板と入稿3ファイルの SHA-256 を記録します。`--check-only` で出力を上書きせずに再照合できます。DRC の詳細は `ecad/build/drc.json` にあります。

ローカルの検査範囲には JLCPCB のアップロード後の部品マッチング、製造性審査、実機での充電・無線・ケース操作の確認は含まれません。入稿仕様は JLCPCB の [Gerber とドリル](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-6)、[BOM](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly)、[CPL](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) を参照してください。
