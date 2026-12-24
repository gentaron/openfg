# 0円チラシ

世界の「無料で使えるもの」を毎日集めて、日本語で探せるようにする自分専用のサイトです。

## しくみ

1. `collect/collect.py` が毎日、公開リストと期間限定の配布情報を集める（GitHub Actions）
2. 重複をまとめ、「登録なし」「カード不要」などの条件を拾う
3. 無料枠の AI が、GitHub と Hacker News の新顔を選別し、今日の目玉を6つ選び、英語の説明を日本語にする
4. 結果を `data` ブランチの `catalog.json` に置く。`site/` の画面（Netlify）がそれを読むので、データの更新にデプロイはいらない

読めない仕入れ先があっても、前回の分を残して続けます。状況はサイトの一番下で確認できます。

| 場所 | 中身 |
|---|---|
| `collect/collect.py` | 収集。仕入れ先は `SOURCES` に1行足せば増やせる |
| `collect/ai.py` | AI の仕事。モデルの名前と1日の上限も、ここにある |
| `collect/picks.json` | 手で選んだ定番 |
| `site/` | 画面 |
| `netlify/edge-functions/gate.js` | 合言葉の確認。合言葉は Netlify の環境変数 `SITE_KEY` |

## AI の鍵の設定

どちらか1つで動きます。両方入れると、片方が上限に達しても、もう片方で続けます。カードの登録はいりません。鍵がない間も、毎日の収集は続きます。

1. 鍵を作る
   - **Groq（おすすめ）**: <https://console.groq.com/keys> にログインし、「Create API Key」を押してコピーする。前に作った鍵が手元にあれば、それでよい
   - **Gemini**: <https://aistudio.google.com/apikey> に Google アカウントでログインし、「Create API key」を押してコピーする
2. [このリポジトリの Secrets](https://github.com/gentaron/openfg/settings/secrets/actions/new) を開き、下のとおり入れて「Add secret」を押す

   | Name | Secret |
   |---|---|
   | `GROQ_API_KEY` | Groq の鍵 |
   | `GEMINI_API_KEY` | Gemini の鍵 |

3. すぐ試すなら、[Actions の collect](https://github.com/gentaron/openfg/actions/workflows/collect.yml) で「Run workflow」を押す。押さなくても、次の朝の更新から動く
4. サイトの一番下に、使った AI の名前と日本語にした件数が出れば成功

AI に送るのは、公開リストにある名前と説明文だけです。Gemini の無料枠では、送った内容が Google の製品の改善に使われることがあります。鍵は Secrets だけに入れ、ファイルやチャットには書かないでください。

## 確認

```sh
python3 -m unittest discover -s collect
python3 collect/collect.py catalog.json
```

作業手順の決まりは [AGENTS.md](AGENTS.md) にあります。

## 仕入れ先

free-for.dev、public-apis、awesome-free-llm-apis、awesome-selfhosted、awesome-public-datasets、free-programming-books、awesome-stock-resources、design-resources-for-developers、GamerPower、GitHub の新着リポジトリ、Hacker News の Show HN
