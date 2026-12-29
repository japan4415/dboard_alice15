# KiCad フットプリントの出典と再生成

[プロジェクトのライブラリテーブル](../../fp-lib-table) で次の3つを登録しています。通常のビルドと基板の編集には、ここに同梱したファイルを使います。

| ライブラリ | 収録内容 |
|---|---|
| `discord_original.pretty` | ver.1 の MX/Alps スイッチ7種類、BLEMicroPro、電池ホルダー、電源・リセットスイッチの計11種類 |
| `dboard_logo.pretty` | ver.1 の `logo_LED_v1`、`test_name`、`test_cresit` の3種類。名前は元データに準拠 |
| `dboard_v4.pretty` | ver.4・ver.5 共通の XIAO、KiCad 標準ライブラリ由来の8種類、C3 用の別名の計10ファイル |

## ver.1 の再抽出

[元の基板](../../../dboard_alice15_ver.1.kicad_pcb) を KiCad 9.0.2 の `pcbnew` で読み、同名の部品から回転角の絶対値が最小のものを選びました。位置・回転・ネットを初期化し、リファレンスを `REF**` に置き換えています。スイッチの非めっき穴からはマスクと重なる `F.SilkS` を除去し、パッドを持たないロゴは BOM・部品配置ファイルの対象外にしました。

ver.5 の波模様と重ならないように、MX/Alps スイッチ7種類は抽出時に14 mm角の外形線を `F.SilkS` から `F.Fab` に移します。部品番号は表面の `F.SilkS` に移し、鏡像を解除します。位置は KiCad のローカル座標で (−0.65, −4.05) mm、文字サイズは0.95 mm、線幅は0.15 mmです。元の ver.1 基板とパッド形状はそのままです。

再抽出するときだけ、KiCad 9 の `pcbnew` をインポートできる Python が必要です。以下は Debian 13 の例です。リポジトリ直下から一時ディレクトリに出力し、既存ファイルと比較します。

```bash
out="$(mktemp -d)"
uv run --no-project --python /usr/bin/python3 python ecad/extract_legacy_footprints.py "$out"
diff -ru ecad/elec/footprints/discord_original.pretty "$out/discord_original.pretty"
diff -ru ecad/elec/footprints/dboard_logo.pretty "$out/dboard_logo.pretty"
```

## ver.4・ver.5 共通の部品

XIAO は [Seeed の SMD ランド寸法](https://github.com/Seeed-Studio/OPL_Kicad_Library/blob/master/Seeed%20Studio%20XIAO%20Series%20Library/XIAO-nRF52840-SMD.kicad_mod) と [端子配置図（4ページ）](https://www.seeedstudio.com/blog/wp-content/uploads/2022/08/Seeed-Studio-XIAO-Series-Package-and-PCB-Design.pdf#page=4) を参照し、基板中央が原点、USB-C が上になるよう作成しました。端面の 1〜14 に加えて、メーカーの 19・20 を本設計の 15（BAT+）・16（BAT−）として収録しています。未使用のデバッグパッドと NFC パッドは省いています。

<a id="xiao-rf"></a>

### XIAO の7番パッドとアンテナ

7番パッド（D6 / P1.11）のみ、Seeed の KiCad データから RF 側を 0.25 mm 短くしました。幅は 2.75 mm のまま、高さを 2.00 mm から 1.75 mm に変更し、KiCad のローカル Y 座標を 7.620 mm から 7.495 mm に移しています。6番側の端は 6.620 mm のままです。RF 側の端は 8.370 mm となり、禁止領域の上辺（8.500 mm）まで 0.130 mm 空きます。メーカーの標準ランドと異なるため、量産前に試作でこの端子のはんだ付けを確認してください。

禁止領域は `Spec.lean` の `bleAntennaKeepOut` と同じ位置・寸法で、U1 の移動に追従します。現行の2層基板の `F.Cu` と `B.Cu` に設定しています。内層を追加する場合は、禁止領域の対象層と検証も更新してください。

### KiCad 標準ライブラリ由来の部品

以下の8種類は [KiCad Footprint Libraries 9.0.2](https://gitlab.com/kicad/libraries/kicad-footprints/-/tree/9.0.2)（Debian `kicad-footprints 9.0.2-1`）を元にしています。外部の3Dモデル参照は削除しました。

- `Button_Switch_SMD:SW_SPDT_PCM12` を基に、K1 の本体中心を原点、レバーを左向きにした `SW_SPDT_PCM12_Left` を作成しました。基板端を越えるレバーのシルクを除き、F.Fab の外形は維持しました。K1 は [C&K PCM12SMTR](https://www.littelfuse.com/assetdocs/littelfuse-ck-slide-pcm-series-datasheet?assetguid=d2f6a96c-7a9a-4c4e-a5aa-4fe3075dffe5#page=2) です。端子間隔は 3.0 / 1.5 mm、位置決め穴は径 0.9 mm、間隔 3.0 mm です。干渉検査には本体 2.6 × 6.7 mm と固定金具を含む 2.8 × 8.0 mm の範囲を使います。
- `Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal` は固定金具2個を無番号にし、形状とペースト層を維持しました。J2 の干渉検査は原点から固定金具のパッドまでを含む 8.2 × 9.2 mm の範囲を使います。[部品図](https://www.lcsc.com/datasheet/C54582899.pdf) の高さ 5.6 mm は Z 方向です。
- `Capacitor_SMD:C_0603_1608Metric` は C1・C2（100 nF）用です。atopile 0.2 は同じフットプリントの部品に先頭の型番を割り当てるため、C3（1 µF）には同じ形状を `C_0603_1608Metric_Bulk` として同梱しました。第3段階で両者のランド形状を照合します。
- `Resistor_SMD:R_0603_1608Metric`
- `Diode_SMD:D_SOD-123`
- `LED_SMD:LED_0603_1608Metric`
- `Package_SO:SOIC-16_3.9x9.9mm_P1.27mm`
- `TestPoint:TestPoint_Pad_D1.0mm`

上記8種類およびその変更分は © 2025 KiCad Community, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)（[KiCad ライブラリの例外条項](https://www.kicad.org/libraries/license/)付き）です。
