# 開発ワークフロー・運用ガイド

このドキュメントでは、`dboard_alice15` を継続開発するための環境構築・変更手順・トラブルシューティング・PR チェックリストをまとめます。

---

## 1. 開発環境のセットアップ

### 1.1 Lean 4（形式検証）
`elan` がインストールされていれば、`formal/lean-toolchain`（`leanprover/lean4:v4.36.0`）に従って自動的に正しいツールチェインが使われます。

```bash
# 未インストールの場合（macOS / Homebrew）
brew install elan-init
export PATH="$HOME/.elan/bin:$PATH"

# 動作確認
cd formal && lake build
```

### 1.2 Python（atopile + build123d）
`atopile` と `build123d`（OpenCASCADE バイナリホイール）の互換性のため、**Python 3.12** を使用します。

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

# 動作確認
.venv/bin/ato --non-interactive --version
.venv/bin/python -c "import build123d; print(build123d.__version__)"
```

> **重要**: `ato` コマンドは初回対話セットアップを防ぐため、自動化やスクリプト内では常に `--non-interactive` を付与してください。

---

## 2. 日常の変更ワークフロー

**基本原則**: 座標・角度・外形・マトリクス・MCU ピン・スタックアップを変更する場合は、**必ず `formal/DboardAlice15/Spec.lean` を編集し、`./scripts/verify_all.sh` を実行**してください。

### ケース A：キー配置・傾斜角・外形・スタックアップを変更する
1. `formal/DboardAlice15/Spec.lean` の `allKeys`, `bodyOutline`, `raisedEdge`, `nonKeyComponents`, `gasketCaseSpec` 等を編集します。
2. 一括検証を実行します：
   ```bash
   ./scripts/verify_all.sh
   ```
3. 基板との差分で第3段階が止まったら、[KiCad の更新手順](#kicad)に従って配置と配線を更新します。再度一括検証を実行し、`mcad/outputs/*` まで生成されることを確認します。

### ケース B：回路ブロック・定格・部品を追加・変更する
1. 汎用コンポーネントやサブ回路は `ecad/elec/src/components.ato`、トップレベル接続は `ecad/elec/src/dboard_alice15.ato` を編集します。
2. 電圧・電流・分圧などの電気的制約は `atopile` の `assert` として明示し、システム全体の定格・ディレーティング・保護回路仕様は `formal/DboardAlice15/SchematicChecklist.lean`、実ネットリストの接続 ERC ルールは `formal/NetlistErc.lean` にも反映します。
3. `./scripts/verify_all.sh` でアサーション・BOM・ネットリスト生成および Lean 4 の 12 ルール実ネットリスト ERC 通過を確認します。

### ケース C：ケース構造・プレート形状・ネジ穴配置を変更する
1. `mcad/generate_cad.py` のパラメータ（`WALL_MARGIN_MM`, `CORNER_FILLET_MM`, `compute_mounting_holes` 等）や形状生成ロジックを編集します。
2. 新しい部品や壁構造を追加した場合は、必ず `assert_zero_interference(...)` を追加して OpenCASCADE の 3D 干渉チェック対象に含めてください。
3. `./scripts/verify_all.sh` を実行し、出力された `.step` / `.stl` / `.glb` / `.dxf` / `.svg` を確認します。
4. 第6段階では天板に意図しない貫通穴やくぼみがないことを確認し、[キーの移動量と ANSI 配列の幅](VER5.md)、プレート開口と [K1 の操作位置](ARCHITECTURE.md#k1-のレバーと指の通り道)の回帰テストも実行します。`uv run -m unittest discover -s mcad -v` で個別に確認できます。プレートは回転したキーの左右の開口と連結部について、材料の残りや削り過ぎを検出できるかを検査します。K1 は旧開口との比較、可動域の両端、指がレバーの先端にしか触れない場合の検出を確認します。

---

<a id="kicad"></a>

### KiCad 9 で ver.5 の基板を開く・更新する

[プロジェクト](../ecad/dboard_alice15.kicad_pro) から [配線済みの基板](../ecad/dboard_alice15.kicad_pcb) を開きます。[fp-lib-table](../ecad/fp-lib-table) は `${KIPRJMOD}` からの相対パスで [3つのライブラリ](../ecad/elec/footprints/) を参照します。閲覧時にネットリストの取り込みやグローバル登録は不要です。

1. 配置や回路を変更するときは設計仕様を先に編集し、リポジトリ直下で `./scripts/verify_all.sh` を実行します。第3段階では `ecad/build/default.net` を再生成して既存の基板と照合します。基板ファイルの自動上書きは行いません。
2. 回路を変更した場合は、PCB エディターの「ネットリストをインポート」で `ecad/build/default.net` を選び、リファレンスで照合します。「ネットリストの読み込みとテスト」で差分を確認して PCB を更新します。
3. 配置・配線を変更したら、`B` キーで両面の GND ゾーンを再充填して保存し、再度一括検証を実行します。`kicad-cli` が見つからない環境では配置とネットの照合まで行い、DRC の省略を表示します。
4. 基板変更時は KiCad 9 の `kicad-cli` が使える環境で `uv run python ecad/verify_board.py --require-drc` を実行します。警告を含む違反と未接続がともに0件であることを `ecad/build/drc.json` で確認できます。

基板の照合処理を変更した場合は、ネットリスト生成後に `uv run python ecad/test_verify_board.py` を実行します。実基板のデータをメモリ上で変更し、余分な切り抜き、内層の追加、GND の未充填、配線がないネット、部品の外接矩形からのパッドのはみ出し、スイッチの片方のパッドの誤接続を検出できるか確認します。

部品はすべて表面に配置し、信号線は 0.20 mm、電源・GND 配線は 0.36 mm、ビアは外径 0.60 mm・穴径 0.30 mm です。MX 用と Alps 用の端子は両方を接続しています。

スイッチとダイオードの番号は Lean 仕様に従い、初代の欠番 61・62 を維持します。電源スイッチは `K1`、電池コネクタは `J2` です。初代の電池ホルダー `BC1`・`BC2` とリセットスイッチ `SW68` は ver.5 の親基板には実装しません。

atopile 0.2 は MPN で BOM を集約するため、スイッチは幅ごとに `MX-ALPS-SW-1U` などの内部品名を使います。`default.csv` の LCSC 欄には MPN が出力されます。発注には [JLCPCB 用の生成・検証手順](JLCPCB.md)で出力した BOM と CPL を使ってください。

第3段階の `ecad/verify_footprints.py` は、BOM とネットリストの採番・型番・表示値・フットプリントを照合し、キー幅、端子番号、ローカル参照、初代のパッド形状とロゴのポリゴンも検査します。単独で再確認するには、ビルド後に `uv run python ecad/verify_footprints.py` を実行します。

**配置時の注意**　ネットリストには配置座標が含まれません。`spec/dboard_alice15.verified.json` の `keys`、`components`（BAT1 を除く）、`pcb_placements` の中心を、`pcb_origin_mm` 基準で `(70 + x, 220 - y)` mm に変換します。回転角は維持します。各ダイオードは対応するキーの下に置き、斜めの基板端に近い D63 は 0.60 mm キー側に寄せています。K1 はレバーを左向きにした `SW_SPDT_PCM12_Left` です。U1 と K1 はどちらも本体中心が原点で、回転角は 0° です。

| 部品 | 仕様上の中心座標（mm、Y 上向き） | 基板端の銅箔クリアランス |
|---|---|---:|
| U1（XIAO） | (141.90, 132.00) | 背面 2.66 mm |
| K1（電源スイッチ） | (−14.40, 97.00) | 左辺 0.54 mm |

第3段階では上記2部品について、固定金具を含むパッドから該当する辺までの距離を KiCad プロジェクトの設定値（0.50 mm）と比較します。USB-C 開口とアンテナ禁止領域は U1 の位置に追従します。

**U1 の RF 禁止領域**　U1 のフットプリントには、表裏の銅箔層で配線・ビア・パッド・銅箔ゾーン・他のフットプリントを禁止する `10 × 4 mm` の領域があります。第3段階でこの領域と Lean 仕様を照合し、U1 自身の全16パッドの外接矩形も検査します。最小の間隔は7番パッドの `0.13 mm` です。

旧版の U1 をすでに配置した基板では、PCB エディターの「ツール」→「ライブラリからフットプリントを更新」でリファレンス `U1` を指定してください。ネットリストの再取り込みだけでは同名のフットプリントの形状が更新されないことがあります。配線後は銅箔ゾーンを再塗りつぶしして DRC を実行し、製造前に [7番パッドの変更点](../ecad/elec/footprints/README.md#xiao-rf) を確認してください。

## 3. 検証エラーが出たときの読み方

### Lean 4 で証明が失敗した場合
`formal/DboardAlice15/Proofs.lean` のどの定理が落ちたかで原因が即座に特定できます。

| 失敗した定理 | 意味と対処 |
|---|---|
| `board_regions_valid` | 基板本体・背面の凸領域の向き、接続辺、下側の重なりを確認する |
| `keycaps_separated_by_0_8mm` | いずれかの 2 キーのキーキャップ隙間が 0.80 mm 未満（衝突または近すぎ）。座標または `widthQtrU` / `angle` を見直す |
| `plate_cutouts_separated_by_4_3mm` | プレート上のスイッチ・スタビライザー穴間リブが 4.30 mm 未満。プレート強度不足の恐れあり |
| `plate_cutouts_inside_board_by_2_4mm` | スイッチ・スタビライザー穴が基板外枠に近すぎる（2.40 mm 未満）か外にはみ出している |
| `same_side_components_non_overlapping` | 基板の同じ面（`top`/`bottom`）にある電子部品同士が干渉している |
| `antenna_keepout_clear_of_components` / `switches` | BLE アンテナ Keep-out 領域（`10.0 × 4.0 mm`）に部品・LiPo・スイッチが接近しすぎている |
| `gasket_case_spec_valid` | ガスケット圧縮率・床厚・薄型 LiPo／ハンダピンたわみ余裕・天井余裕・M3 インサート肉厚のいずれかが破綻 |
| `matrix_cells_unique` / `mcu_pins_valid_and_unique` | 同じ `(row, col)` や同じ `XIAO nRF52840` パッド／GPIO が重複割当されている |
| `electrical_ratings_safe` | VDD 範囲・LiPo 0.5C 充電上限・ADC 分圧上限（≤ 3.1V）のいずれかが破綻 |

### build123d の 3D 干渉チェックが失敗した場合
`3D INTERFERENCE DETECTED: <partA> intersects <partB> by <vol> mm^3!` が表示されます。
`mcad/outputs/full_assembly.step` または `.glb` を開いて該当部品の Z 高さ・切欠きマージンを確認してください。

---

## 4. 3D プリント・プレビュー・別体プレート発注

**ver.6** は `mcad/outputs/v6/left/` と `mcad/outputs/v6/right/` を使います。[Bambu Lab A1 でのケース印刷、プレートの発注、ガスケットの準備](VER6.md#製造と組み立て)を参照してください。以下は一体型の [ver.5 の入稿ファイルと見積条件](VER5.md)です。

`./scripts/verify_all.sh` 実行後、`mcad/outputs/` に以下が生成されます（Git 管理外）。

- **3D プリンター用（そのままスライサーへ投入可能な印刷姿勢）**:
  - `bottom_case_print.stl` — 5° 接地面が `Z = 0` にフラット配置済み
  - `top_case_print.stl` — 天面が `Z = 0` になるよう 180° 反転済み（サポートレス印刷向け）
- **別体 1.5 mm スイッチプレート発注用（FR4 / アルミ / アクリル）**:
  - `switch_plate.dxf` / `switch_plate.svg` / `switch_plate.step`（65 MX 穴＋5 キー分の左右 10 か所のスタビライザー開口＋9 ガスケットタブ）
- **macOS QuickLook / 3D 確認**:
  - Finder で `full_assembly.stl` や `bottom_case_print.stl` を選びスペースキー
  - FreeCAD / Fusion 等で `full_assembly.step`, `bottom_case.step`, `top_case.step` を開く
  - VS Code 拡張 **OCP CAD Viewer** や **glTF Tools**（`full_assembly.glb`）で確認

---

## 4.5 RMK ファームウェア（Rust / Embassy / Vial）のビルドと書き込み

**ver.6** は `firmware/split/` にある左右別の実装を使います。[ver.6 の手順とブートローダーの条件](VER6.md)を先に確認してください。以下は一体型の **ver.5** 用です。

`./scripts/verify_all.sh` は `firmware/rmk/` の生成とキー対応を検査します。実機向けのビルドと書き込みは検査対象外です。RMK の起動部は雛形なので、対象バージョンに合わせて `firmware/generate_rmk.py` で起動処理を実装して再生成してから、次の手順でビルドします。

```bash
cd firmware/rmk
rustup target add thumbv7em-none-eabihf
cargo build --release
# 生成された ELF を cargo-make / elf2uf2 等で .uf2 へ変換し、XIAO のリセット 2 回押しで出現するドライブへコピー
```

`firmware/rmk/` 以下を直接編集すると再生成で変更が消えます。キーマップや SPI 制御も生成元で変更します。

## 5. Git 運用・ローカル検証方針・PR チェックリスト

### 検証実行方針（CI なし・ローカル完結）
本リポジトリは個人開発のため、**GitHub Actions 等のリモート CI は導入していません**。
すべての形式証明・回路ビルド・3D 干渉検査は、コミット・PR マージ前にローカル環境で以下を実行して担保します：

```bash
./scripts/verify_all.sh
```

### コミット対象 / 対象外
- **コミットする**:
  - `formal/` ソースコード
  - `spec/*.verified.json`（一体型と分割型の左右）
  - `firmware/split/` のソース、設定と Cargo.lock、`firmware/generate_split.py`、`ecad/elec/src/split_board.ato.in`
  - `ecad/ato.yaml`, `ecad/*.py`, `ecad/elec/src/*.ato`, `ecad/elec/footprints/`, `ecad/fp-lib-table`, `ecad/*.kicad_pro`, `ecad/*.kicad_pcb`
  - `mcad/generate_cad.py`, `scripts/`, `docs/`, `requirements.txt`
- **コミットしない（`.gitignore` 管理）**:
  - `.venv/`, `formal/.lake/`, `ecad/build/`, `ecad/.ato/`, `mcad/outputs/`, `firmware/split/target/`

### PR 作成前チェックリスト
- [ ] `./scripts/verify_all.sh` が警告・エラーなしで完走する
- [ ] `formal/` 内に `sorry` や `axiom` の追加がない
- [ ] `spec/dboard_alice15.verified.json` と `ecad/elec/src/matrix_generated.ato` が最新の `Spec.lean` と同期されている
- [ ] ver.6 の変更では左右別の JSON、回路と配列を再生成し、[両側の DRC と ARM ビルド](VER6.md)を確認した
- [ ] 仕様・座標系・検証項目を変更した場合、`docs/ARCHITECTURE.md` / `docs/DEVELOPMENT.md` を更新した
