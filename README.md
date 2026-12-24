# 0円チラシ

世界の「無料で使えるもの」を毎日集めて、日本語で探せるようにする自分専用のサイトです。

## しくみ

1. `collect/collect.py` が毎日、公開リストと期間限定の配布情報を集める（GitHub Actions）
2. 重複をまとめ、「登録なし」「カード不要」などの条件を拾い、結果を `data` ブランチの `catalog.json` に置く
3. `site/` の画面（Netlify）がその `catalog.json` を読む。データの更新にデプロイはいらない

読めない仕入れ先があっても、前回の分を残して続けます。状況はサイトの一番下で確認できます。

| 場所 | 中身 |
|---|---|
| `collect/collect.py` | 収集。仕入れ先は `SOURCES` に1行足せば増やせる |
| `collect/picks.json` | 手で選んだ定番 |
| `site/` | 画面 |
| `netlify/edge-functions/gate.js` | 合言葉の確認。合言葉は Netlify の環境変数 `SITE_KEY` |

説明文の日本語化は、リポジトリの Secrets に `GROQ_API_KEY` を入れると始まります（1日に最大800件ずつ）。

## 確認

```sh
python3 -m unittest discover -s collect
python3 collect/collect.py catalog.json
```

作業手順の決まりは [AGENTS.md](AGENTS.md) にあります。

## 仕入れ先

free-for.dev、public-apis、awesome-free-llm-apis、awesome-selfhosted、awesome-public-datasets、free-programming-books、awesome-stock-resources、design-resources-for-developers、GamerPower
