# stellasora-data

Stella Sora（ステラソラ）のファンサイトどうしで使うための、共有データです。
計算ツール「[巡遊者の計算ノート](https://sim.stella-tool.com)」と「[プリセット共有サイト](https://preset.stella-tool.com)」が使っているデータを、ほかのサイトでも使える形にしています。

- 非公式のファンメイドのデータです。ゲームの運営会社とは関係ありません。
- データの出どころは、**ゲームの画面・公開されている Wiki・有志の実測**だけです。ゲームのファイルの解析はしていません。
- 状態：**準備中**（2026-11-04）。形が変わることがあります。

## ライセンスと出典の書き方

- データ（`v1/` `schema/` `examples/`）：**[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.ja)**（[LICENSE](LICENSE)）
- プログラム（`tools/`）：MIT（[LICENSE-code](LICENSE-code)）

使うときは、次のように出典を書いてください（サイトの下の方や、記事の最後など）。広告つきのサイトでも使えます。

> データ：stellasora-data（巡遊者の計算ノート） https://github.com/freiheit-freisein/stellasora-data （CC BY 4.0）

データを変えて使ったときは「一部を変更」と書き添えてください。

ゲーム内の文章・画像はゲームの運営会社のものなので、このリポジトリには入れていません（素質の説明文も入れていません）。

## ファイル

| ファイル | 中身 | 件数 |
|---|---|---|
| `v1/trekkers.json` | 巡遊者（ID・日本語名・英語名・属性・レア度・クラス） | 41 |
| `v1/potentials.json` | 素質（キー・枠・日本語名・英語名・数値） | 1312 |
| `v1/effects.json` | 素質の効果の分類（計算ツールが使うもの。確かさつき） | 1312 |
| `schema/*.schema.json` | 上のファイルと編成データの形（JSON Schema） | |
| `examples/build.json` | 編成データの例 | |

どのファイルも同じ形です：

```json
{ "schema": 1, "updated": "2026-11-04", "license": "CC-BY-4.0", "source": "…", "items": [ … ] }
```

## 共通のルール

### 持っている項目だけ書く・読めるものだけ読む

- 必須の項目は、ファイルの `schema` と、1件ずつの `id` だけです。ほかはすべて省略できます。
- 持っていない項目は **書きません**（`null` も書きません）。
- 読む側は：
  - 知らない項目は **無視** します（エラーにしない）。
  - 読めなかったもの（知らないID、形の違う値）は **飛ばして、利用者に知らせます**。
  - 足りない項目は、読む側の初期値で埋めます。
- `schema` の番号は、互換性が壊れる変更のときだけ上げます。項目を足すだけなら上げません。

### キー（id）

| 対象 | キー | 例 |
|---|---|---|
| 巡遊者 | ゲームの素質プリセットコードに入っている巡遊者ID（数値） | `112`（セイナ） |
| 素質 | `巡遊者ID:役割:種類:枠`。役割 = `main`（主力用）／`support`（支援用）、種類 = `core`／`sub`、枠 = プリセットコードの中の番号（コア0〜3・サブ0〜11） | `112:main:core:0` |
| ロスレコ・徽章の項目・敵 | 計算ツールで使っている短い名前 | `mirai`、`elemDmg`、`stomp` |

- 名前（日本語・英語）はキーではありません。名前は変わることがあります。
- 一度公開したキーは変えません。使わなくなったものは `deprecated: true` を付けて残します。
- IDを持っていないサイトは、名前で照合してください。全角・半角や空白をそろえて比べ、日本語名で決まらなければ英語名で比べます。それでも決まらないものは「読めなかった」として扱い、似た名前に当てないでください。

### 出典と確かさ

- `nums.source`、`effects` の `status` のように、値がどこから来たか・どれだけ確かかを書きます。
- `source` の値：`game`（ゲームの画面）／`measured`（実測）／`wiki_ja`／`wiki_en`／`interp`（補間・推定）
- 素質の数値は、ゲーム内で確認できるのは Lv1 と Lv6 だけです。`nums`（英語Wiki）は古い値が多いので、参考にしてください。

## 編成データ（stellasora-build）

サイトどうしで「この編成」を受け渡すための形です。`format` と `schema` 以外は、すべて省略できます。持っている情報だけ書いてください。

```json
{
  "format": "stellasora-build",
  "schema": 1,
  "from": "https://example.com",
  "team": [
    {
      "trekker": 162,
      "copies": 5,
      "potentials": [ { "id": "162:main:core:0" }, { "id": "162:main:sub:7", "lv": 6 } ],
      "emblemTotal": { "resPen": 110, "critRate": 0.15 }
    },
    { "trekker": 115, "copies": 3 },
    { "name": "ティリア" }
  ],
  "records": { "main": [ { "id": "mirai", "rank": 6 } ] },
  "meta": { "boss": "kubo", "score": 2646192, "mvp": 162 }
}
```

| 項目 | 意味 |
|---|---|
| `team` | 1人目が主力、2・3人目が支援。`trekker`（ID）が無ければ `name`（名前）でもよい |
| `copies` | 巡遊者の凸数（0〜5） |
| `potentials` | 素質。`id`（素質のキー）か、`role` `kind` `slot`、または `name`。`lv` はサブ素質のLv（コアは省略） |
| `emblems` | 徽章を1枠ずつ：`[{ "kind": "triangle" / "circle" / "star", "slots": [{ "key", "q" }] }]` |
| `emblemTotal` | 徽章の合計だけ（項目のキー → 値。割合は 0.15 = 15%）。1枠ずつが分からないときに使う |
| `skills` | スキルLv（`basic` `main` `support` `ult`） |
| `records` | ロスレコ（`main` `sub`）。`id` か `name`、`rank`（突破。ゲーム内の表記 I〜VI を 1〜6 で書く。`"IV"` のような文字でもよい） |
| `meta` | スコア・ボス・MVP・日付・元のURLなど。計算には使わないが、残したい情報。`boss` は敵の名札（`stomp` `deep` `kubo` など）か名前 |

### 巡遊者の計算ノートで開く

次のどれかで読み込めます。読み込んだあと「読み込めたもの」「入れられなかったもの」の一覧が出ます。

- URL：`https://sim.stella-tool.com/sim.html#b=<編成データ>`。`<編成データ>` は、JSON を UTF-8 にして Base64URL（`+` → `-`、`/` → `_`、末尾の `=` なし）にしたもの。リンクやボタンにすると、押した人の画面でそのまま開きます。

  ```js
  const b = btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(build)))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  const url = "https://sim.stella-tool.com/sim.html#b=" + b;
  ```

- 「読み込む・作る」の画面の「ほかのサイトの編成データを読み込む」に、JSON を貼り付ける、または `.json` ファイルを選ぶ。

計算ノートでの扱い：

- 書いていない項目は、計算ノートの初期値になります（読み込む前の入力は使いません）。
- `emblemTotal`（徽章の合計）は、徽章の枠を使わず（オフにして）、「その他」の加算の欄に入れます。スキル・素質のレベル上昇など、加算の欄に無い項目は入れられません。
- ロスレコの `rank`（1〜6）は、計算ノートの「突破 I〜VI」に入れます。
- 巡遊者の `level` は使いません（Lv90 で計算します）。

## 確かめ方

```
pip install jsonschema
python tools/check.py
```

形・キーの重複・キーと中身が合っているかを確かめます。

## 更新・修正

- 間違いを見つけたら、Issue か Pull Request でお知らせください。ほかのサイトの方も歓迎です。
- 今は、計算ツールのデータから `python tools/import_calc.py` で作っています。
- 更新の記録は [CHANGELOG.md](CHANGELOG.md) にあります。
