<div align="center">

# omnilane

<img src="docs/hero.ja.png" alt="omnilane が各サブタスクを Claude Code・Codex・Grok・Antigravity の最適なモデルへ振り分ける" width="820"/>

[![ci](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml/badge.svg)](https://github.com/Seraphim0916/omnilane/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/Seraphim0916/omnilane)](LICENSE)
[![version](https://img.shields.io/github/v/tag/Seraphim0916/omnilane?label=version)](https://github.com/Seraphim0916/omnilane/tags)

[English](README.md) · [繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · **日本語** · [한국어](README.ko.md)

</div>

## omnilane とは？

omnilane は、Claude Code、Codex、Grok Build、Antigravity からのタスクを、作業の種類に応じてレーンに設定されたモデルへ振り分けます。既存のモデルサブスクリプションや対応 API を共通のコマンドで使い、権限と実行結果を確認したいユーザーや AI アシスタント向けのツールです。新たなホスト型サービスではなく、ローカルのルーティング表と検証済みモデルセレクターを使って、対応するネイティブサブエージェントやベンダー CLI を実行します。

## インストールと初回実行

対応ベンダー CLI（`codex`、`claude`、`grok`、`agy`）を少なくとも一つインストールしてログインし、Python 3.9+ と npm を用意してください。以下は、そのログイン情報を利用できるデスクトップのターミナルで、人間が実行する手順です。初期化ではベンダーをプローブし、実際にタスクを実行して確認するため、利用枠を消費します。タスクの文面は変更できます。最初のタスクは読み取り専用です。

```bash
npm i -g omnilane &&
omnilane resign --init &&
omnilane doctor &&
env OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1 \
  omnilane route --mode advise --workdir "$PWD" consult "ファイルを変更せず、このプロジェクトの概要を説明してください"
```

初期化が成功し、doctor で必要な対象が利用可能と確認できてから、ディスパッチを続けてください。`--init` は最初のローカルオーバーレイ（CLI セレクターがどのモデルに到達するかの検証記録）を作成・検証し、初回の信頼済み署名者を記録して、バックアップ後の `local.sh` に登録します。既存のオーバーレイがある場合は拒否されます。CLI の更新、runner の変更、またはプローブエンジンの変更では、`omnilane resign`（または日次ジョブ）が承認済み出所のまま新しいツールを**モデルリクエストを一切送らずに**再固定します。検証済みの行は「ディスパッチ確認待ち（pending dispatch confirmation）」として引き続き利用でき、各実ディスパッチで CLI が返したモデルにより確認または拒否されます（`docs/transport-overlay.md` の「After a tool change」参照）。プローブを消費するのは、一度もプローブしていない行・期限切れの行・変更された行のみです。ベンダー全体を再検証したい場合は `omnilane resign --vendor VENDOR --full` を実行してください。署名者やインストール出所が変わった場合は引き続き承認が必要です。初期化には対話型ターミナルが必要です。変更済み・安全でない署名者を承認することはできず、ローカルの自己署名 CLI は別途、人間の確認が必要です。

環境変数の指定は、**ターミナルを操作する人間としての宣言**です。AI アシスタントは自分の呼び出し元情報を使い、この変数や `--operator-asserted-human` を自分で指定してはいけません。設定方法は後半のリファレンスを参照してください。すべてのベンダーは必要ありません。利用できない候補はスキップされ、呼び出し元のスコア上限とローカル検証も確認されます。 この例の環境変数はそのコマンドだけに適用されます。

## 日常の使い方

`omnilane list` で実効レーンを確認します。初期調査には `triage`、反復的な実装には `bulk-mechanical`、難しいコードの問題には `hardest-coding`、セカンドオピニオンには `hard-judgment` を使います。全レーンはリファレンスにあります。レーンは候補の順序であり、全モデルのインストールや、プロバイダー呼び出し失敗後の別ベンダーへの自動再試行を保証するものではありません。

```bash
omnilane list
omnilane route --mode advise --workdir "$PWD" triage "プロジェクトを調べ、主なリスクを列挙してください"
omnilane route --mode work --workdir "$PWD" bulk-mechanical "README.md の指摘済みの誤字を修正してください"
omnilane route --background --single-shot --mode work --workdir "$PWD" bulk-mechanical "テストを実行し、失敗した項目を修正してください"
omnilane jobs list
omnilane jobs wait JOB_ID --timeout 60
omnilane jobs result JOB_ID
```

`JOB_ID` はバックグラウンド実行で表示された ID に置き換えてください。`advise` は読み取り専用です。`work` は指定作業ディレクトリの変更を許可し、エージェントツールのネットワークアクセスを制限しますが、モデルへの接続は維持します。`jobs wait` は終了を待ち、`jobs result` は回答を読み出します。完了したジョブでも、出力・ファイルの変更・関連テストを確認してから成果を受け入れてください。アシスタント自身のネイティブワーカーは、リファレンスにある別の引き渡し・完了報告手順を使います。

## 拒否されたとき、再署名が止まったとき

拒否は `omnilane: refused (...)`、読みやすい理由、`Next:` の順に表示され、その後に従来の JSON が続きます。旧形式の出力が必要なスクリプトでは `OMNILANE_REFUSAL_JSON_ONLY=1` を設定してください。まず `failed_gate`、`reason`、`next_command`、`eligible_lanes` を確認します。再署名の要約には、対応が必要なベンダーごとの理由と次のコマンドを示す `attention` リストもあります。`installed: true` は検証済み変更のインストールを示し、すべての行の利用可能性を意味しません。

表の `VENDOR` と `MODEL` は診断に出た名前に置き換えてください。`whoami` は一回のツール呼び出しで単独実行し、パイプ、`&&`、後続コマンドを付けないでください。

| 表示 | 意味 | 次のコマンド |
|---|---|---|
| `missing-caller-context` / `caller-identity` | アシスタント起動時のモデルまたは推論強度を読み取れません。 | `omnilane whoami` |
| 呼び出し元のモデル／強度にスコア行がない | 通常のレーンには完全一致のスコア行が必要です。対応ネイティブワーカーは実際の呼び出し元環境を継承できますが、レーンのモデル目標を満たしたことにはなりません。 | `omnilane native-context --vendor VENDOR --model MODEL --inherits-caller-runtime --workdir "$PWD"` の後、リファレンスの `--inherit` 引き渡しを使用 |
| `target-above-effective-ceiling` | 対象が呼び出し元の許可スコアを超えています。拒否に表示された利用可能レーンを確認してください。 | `omnilane route --explain hardest-coding` |
| `runtime-mapping-unverified` または CLI 証拠の変更 | このホストでセレクターが未検証か、実行ファイルが更新されています。 | `omnilane resign --vendor VENDOR` |
| 終了コード 2：オーバーレイ未設定 | 初回設定が未完了です。 | `omnilane resign --init` — 人間が対話型デスクトップターミナルで実行 |
| 終了コード 20：`needs-login-session` | CLI が未ログインか、プロセスからデスクトップのログインを利用できません。まずデスクトップターミナルでログインしてください。 | `omnilane resign --vendor VENDOR` — ログイン済みのそのターミナルで実行 |
| 終了コード 20：`cli-not-installed` / `review-executable-source` | CLI がないか、実行ファイルの出所・署名の確認が必要です。承認しても無効な署名は修復されません。 | `omnilane doctor` の後、ベンダー別の案内に従う |
| 終了コード 20：`provider-verification-incomplete` / `verification-needed` | 検証が未完了です。表示された API、利用枠、ネットワーク、未プローブ行の原因を先に解決してください。 | `omnilane resign --vendor VENDOR` |
| 環境エラーがクールダウン／リセット時刻待ち | 通常の失敗行は明示的に再試行できます。無人実行の再確認待ち行には回数制限とリセット時刻が引き続き適用されます。 | `omnilane resign --retry-failed --vendor VENDOR` — 原因解決後に実行 |
| `deterministic-probe-failure`／モデル・強度の不一致 | 要求と観測結果が一致しません。`--retry-failed` でも自動再試行しません。 | `omnilane doctor` で調べ、CLI／プロバイダーの対応を修正してから新たに検証 |
| 終了コード 60：`partially-re-signed` | 合格したセレクターは導入済みです。保持された行は再確認待ちで、ディスパッチできません。終了コード 20 の保留が優先されます。 | `omnilane resign --vendor VENDOR` — 待機原因の解決後に実行 |
| 終了コード 20：`operator-or-login-needed`、または次の手順に `--approve`、`--allow-shrink`、`--record-signers`、信頼／取消フラグがある | 操作者の判断が必要であり、アシスタントが自己承認してよいという意味ではありません。 | `omnilane doctor` — 人間が証拠を確認してから、指定操作をターミナルで実行 |

## v0.64.0 の新機能

- **AA Intelligence Index v5.0.2 と Claude Mythos 5.2：**スコア表を AA v5.0.2 に再基準化（9 行の整数スコア変更、24 組の呼び出し元／レーン第一候補に影響）、`claude-mythos-5-2`（Fable 5.2 同等スコア）を追加し、バージョン付きドメイン強度メタデータ（`g11` T1）を導入しました。
- **インプレース再署名と実ディスパッチ確認：**CLI／ランナー更新後に `omnilane resign` が変更なしトランスポートをインプレース再ピン留めし、実ディスパッチでモデルを確認します。`--reprobe-selector` による個別再検証、fail-closed 確認台帳、Grok タイムアウト時のリトライ停止を追加しました。
- **パッケージングと CI：**独立した Antigravity プラグインパッケージング、5 言語 README の同期、キャンセル出力のハードリンク証跡保持、並列 macOS CI ゲートを備えました。
- アップグレード：`npm i -g omnilane@0.64.0`。

## v0.63.5 の新機能

- アップグレード後、各ホストで `omnilane resign` を実行し、承認済み v2 スナップショットの転送証明を更新してください。
- v2 スナップショットは実測 88 行、推定 22 行、別名 68 件、比較専用 3 行です。Gemini 4 Neon の high（60）、medium（55）、low（44）は引き続きスコア対象です。Neon XHigh（61）と Hydrogen XHigh（54）は agy が選択子を拒否するため比較専用です。
- Neon high は有効な 11 レーンで Hydrogen high の次の代替候補です。12 レーンの第一候補は変わりません。
- アップグレード：`npm i -g omnilane@0.63.5`。

## v0.63.4 の新機能

- **更新後に `omnilane resign` を実行：**承認済みのスコアポリシースナップショットが `aa-v5.0.1-2026-11-18-v1` に変わり、`gpt-6.2-astra` と `gpt-6.2-sol` の実測 10 行が追加されました。ディスパッチ前にホストのトランスポート証明を更新してください（変更のない既存証明は引き継がれ、新しい `codex` 10 行はプローブが必要です）。
- **GPT-6.2 Astra と GPT-6.2 Sol を追加（0.63.4）：**`aa-v5.0.1-2026-11-18-v1` で OpenAI `gpt-6.2-astra` を **62 / 62 / 60 / 57 / 46**（`max`/`xhigh`/`high`/`medium`/`low`、入力／出力 100 万トークンあたり `$8/$40`）、`gpt-6.2-sol` を **57 / 56 / 55 / 53 / 41**（100 万トークンあたり `$2/$10`、どちらも `reasoning.effort: "none"` を拒否）として収録し、既存の GPT-6 / GPT-6.1 行も維持します。
- **4 つのレーンの先頭を更新・CI 強化（0.63.4）：**`hardest-coding`、`long-context`、`consult` の先頭が `codex gpt-6.2-astra xhigh` に（Gemini 4 Carbon High/Low は `hardest-coding` の 2・3 番目を維持）、`bulk-mechanical` の先頭が `codex gpt-6.2-sol medium`（スコア 53、1 件 3.1 分、`$405`）になり、`hard-judgment`、`taste-final`、`ui-draft`、`fast-agentic` のフォールバックにも `max` 以外の GPT-6.2 行を追加しました。CI は Python マトリックスを並列化し、実ブラウザテストが実行されない場合は失敗します（#202）。
- アップグレード：`npm i -g omnilane@0.63.4`。

## v0.63.3 の新機能

- **更新後に `omnilane resign` を実行：**承認済みのスコアポリシースナップショットが `aa-v5.0.1-2026-11-17-v1` に変わったため、ディスパッチ前にホストのトランスポート証明を更新してください。
- **AA スナップショット更新（0.63.3）：**Gemini 4 Argon Medium の実測スコア 48（生スコア 47.60）が従来の保守的上限 50 を置き換え、明示指定専用の Argon Low の上限も 48 になります。Carbon と Argon の API 単価は 50% 下がり、入力／出力 100 万トークンあたり `$2/$10` になりました。Hydrogen xhigh には `mlcrOverall` 0.211 を追加しました。
- **2 つのレーンの順序を更新（0.63.3）：**Argon Medium は `ui-draft` の 2 番目、`hardest-coding` の Gemini フォールバックでは Hydrogen High の直後に入ります。各レーンの先頭は変わらず、ホスト証明と呼び出し元のスコア上限の検証も引き続き適用されます。
- アップグレード：`npm i -g omnilane@0.63.3`。

## v0.63.2 の新機能

- **キャンセルとタイムアウトのクリーンアップが代替ヘルパーを停止（0.63.2）：** TERM の処理中に代替ヘルパーを起動するヘルパーを、ジョブ固有のマーカーで 2 秒の枠内に再走査し、最後に KILL をかけます。KILL は新しい走査で同じ PID と開始時刻が確認できた場合だけ送ります。`reaped` はクリーンアップ中に見つけた異なるプロセス ID の数、`remaining` は最後の観測値です。ルーティングとポリシーは変わらず、再署名は不要です。
- **クリーンアップ中断時の状態（0.63.2）：** 監督プロセスはクリーンアップ前に `reaped=unknown remaining=unknown` を記録し、途中で強制終了された場合は古い数値ではなく `unknown` を残します。`unknown` はゼロを意味しません。
- アップグレード：`npm i -g omnilane@0.63.2`。

## v0.63.1 の新機能

- **Antigravity デスクトップの識別元の明示（0.63.1）：** Antigravity デスクトップの会話内からの呼び出しは、引き続きその会話で最後に保存されたモデル行から識別します。`omnilane whoami` とディスパッチの出力には「現在のターンとの結び付けは未検証」と表示されるようになりました。呼び出し元コンテキストファイルには `identity_source` ブロックを記録し、会話ごとに分けて保存するため、CLI のコンテキストを上書きしません。レーンとポリシーに変更はなく、再署名は不要です。
- アップグレード：`npm i -g omnilane@0.63.1`。

## v0.63.0 の新機能

- **明示指定のみ（0.63.0）：** `--vendor gemini --model gemini-pro-orchestrator-g1-pro` の代理スコアは **54 = max(Argon high 50, Hydrogen xhigh 54)** です。AA の実測値ではありません。未採点の低い推論強度には、同じベンダー・モデルの上位強度にある最低スコアを上限として使います（Argon medium/low: 50）。車線や価値順位には加えず、人間の免除でもホストの転送証明が必要です。`aa-v5.0.1-2026-11-13-v2` は実測 75 行と派生 23 行です。[設計と制限](docs/reports/aa-orchestrator-2026-11-13.md)。
- **AA v5.0.1 全レーン再順位付け（0.63.0）：** 6 つの価値レーン（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）は先頭に `scripts/aa_rebaseline.py value` の完全なチェーンを置き、残りの採点済みフォールバックを従来の相対順で続けます。**`bulk-mechanical` の第一候補は GPT-6.1 Sol (medium) から GPT-6.1 Sol (xhigh) に変わり**、`coding-overflow` から未採点の Kimi／Qwen／OpenCode を外し、`fast-agentic` は最初のトークン遅延が未公開のため従来の順序を維持します。[レーン再順位付け報告](docs/reports/aa-lane-rerank-2026-11-13.md)。
- **Antigravity デスクトップ版の呼び出し元を識別：** Antigravity デスクトップ版の会話内では、`omnilane whoami` と `native-context` がその会話のローカルデータベースから呼び出し元の Gemini モデルを読み取るため（harness `antigravity-desktop`）、委任が自己申告に頼らなくなりました。実測済みで権限付与可能な Gemini 行だけを受け付け、Gemini 以外のモデルは拒否します。信頼度は Codex のスレッド ID と同じくホストの自己申告です。ツール呼び出しには `omnilane` コマンドだけを置いてください。解析にはサイズ上限があり、信頼できないフィールド内容をエラーに表示しません。[`docs/native-executor.md`](docs/native-executor.md) を参照してください。
- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。** スコアスナップショットは `aa-v5.0.1-2026-11-13-v2` に変わります。実測 75 行とランナーは変わらないため、既存のセレクター証拠は引き継がれます。Orchestrator と低い推論強度の上限セレクターは新規で、このホストで証明するまで（`omnilane resign --vendor gemini`）人間の操作者による免除下でも拒否されます。
- 再署名プローブが `USER`／`LOGNAME` を保持するようになり、Claude Code 2.1.323 以降でプローブ環境が未ログインと誤判定される問題を修正しました。
- アップグレード：`npm i -g omnilane@0.63.0`。

## 📜 リリース履歴

## v0.62.0 の新機能

- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。** スコアスナップショットは `aa-v5.0.1-2026-11-13-v1` に変わります。変更のないセレクター証拠は引き継がれますが、新しい Gemini 4 Carbon と Gemini 4 Hydrogen のセレクター、および変更された 2 つのランナー（`run-openai-compat.sh`、`run-vote.sh`）には新たなホスト証明が必要です。Google AI Ultra のあるホストでは `omnilane resign --vendor gemini` を実行してください。終了コード **60** は合格セレクターが導入済みで、残りが再確認待ちであることを示します。
- **Gemini 4 Carbon**（high 60、medium 58、low 54。Antigravity の Google AI Ultra）を採点しました。high、次に low が `hardest-coding` の先頭に、medium が `ui-draft` の先頭に入ります。**Gemini 4 Hydrogen**（xhigh 54、high 51、medium 41、low 27）も採点し、Argon を含む各レーンで Hydrogen high を Argon high の直後に置きました。どちらも転送証明がなければディスパッチされず、人間の操作者による免除下でも同じです。それまでレーンはこれらを飛ばし、`--model` なしの `--vendor gemini` も同様です。このホストで証明のない行や呼び出し元の上限を超える行は、同じベンダー内で飛ばし（1 行ごとに stderr に 1 行表示）、レーンの次の Gemini 行を確認するため、`hardest-coding` と `ui-draft` は拒否されずに Argon high を選びます。ベンダー固定が別のベンダーへ移ることはなく、証明のない `--model` の明示指定は引き続き拒否されます。
- **3 段階のロスレスなタスク転送。** 純粋な API ベンダーはタスク全体を送り、プロバイダーのコンテキスト長エラーは 1 行の終了コード 2 になります。ファイルを読めるワーカーはバイト上限を超えると、検証済みの作業ディレクトリのファイルポインターを受け取ります。それ以外の宛先は、ジョブ、スレッド、ゴールの状態を作る前に拒否します。詳しくは `docs/task-transport.md` を参照してください。
- インストーラーは短いルーティングブロックだけを書き、既存のマーク付きブロックはその場で置き換えます。`--dry-run` は読み取り専用のままです。
- Codex の `upstream_eof`／`upstream_error` による接続切断はタスク失敗と区別して分類され（終了コード 75）、自動では再開しません。レシートにはそのジョブ専用の `omnilane jobs resume ID` コマンドが表示され、記録されたルートとモードで同じセッションを続行します。
- アップグレード：`npm i -g omnilane@0.62.0`。

## v0.61.0 の新機能

- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。** 変更のないセレクター証拠は引き継がれ、新規・変更行は検証が必要です。終了コード **60** は合格行が導入済みで、残りが再確認待ちであることを示します。`omnilane doctor` で確認し、原因を解決してから再試行してください。
- 承認済み AA Intelligence Index **v5.0.1** スナップショットに **Claude Fable 5.2**（Claude Code **2.1.321+** が必要）を追加し、`hardest-coding` と `hard-judgment` の第一候補にしました。`long-context` は GPT-6 Astra medium が先頭です。明示的なネイティブのモデル／強度行にも現在のスコアが必要です。撤回された組を `native-rows.json` から除くか、対応する継承ワーカーを使ってください。
- 初回設定は `omnilane resign --init` です。拒否には読みやすい次の手順、終了コード 20 にはベンダー別の `attention` 案内が付きます。doctor／overlay-health は引き継いだ行と新規／未プローブ行の数を表示します。
- 一部のプロバイダー検証が失敗しても合格セレクターは利用可能です。無人実行の再確認は回数とリセット時刻を守り、モデル不一致は確定的な失敗として扱います。全体が未認証のスイープは最初のプローブで停止し、同じログイン失敗を繰り返しません。
- アップグレード：`npm i -g omnilane@0.61.0`。

## v0.60.1 の新機能

- このリリースでは `omnilane resign` は不要です。AA スナップショット、ポリシーファイル、レーンは変わっていません。SKILL.md が変わった（Claude Code からバックグラウンドで `jobs wait` を実行する方法）ので、各サーフェスにスキルを再デプロイしてください。
- プロンプトの切り詰めで UTF-8 文字が分断されなくなりました。先頭と末尾の切断位置を文字境界に合わせるため、大きな中国語のタスクも正しい UTF-8 のままです。マーカーは `original`、`cap`、`dropped` のバイト数を示し、切り詰め時には stderr に警告が出ます。上限は変わりません。
- `jobs wait --json` は wait に JSON モードがないことと使える形式を示します。待機プロセスが SIGTERM、SIGHUP、SIGINT で止められたときは、待機が中断されただけでジョブは動き続けていると表示します。終了コードは変わりません。
- `jobs close` の終了レシート待ちは単調時計で計るため、システム時計が飛んでも早く終わったり長引いたりしません。
- origin ポリシーの読み取りはファイルディスクリプタを明示的に管理し、閉じるのは一度だけで、クローズのエラーが元の失敗を隠しません。
- アップグレード：`npm i -g omnilane@0.60.1`。

## v0.60.0 の新機能

- このリリース自体では `omnilane resign` は不要です。AA スナップショットとレーンは変わっていません。各サーフェスが新しい SKILL.md を読むよう、スキルを再デプロイしてください。
- `jobs cancel` とジョブ全体の `--job-timeout` は、プロセスグループを離れたジョブのプロセス（`setsid` 経由など）も停止します。照合はジョブの `OMNILANE_JOB_TOKEN` 環境変数エントリで行い、`jobs --json status` は `leftovers` を報告します。ジョブ内で起動したディスパッチはそのジョブのマーカーを引き継ぎません。
- すべての JSON 読み取りは 256 階層を超える入れ子を明示的なチェックで拒否し、Python 3.9〜3.14 で同じ結果になります。`aa_retry` は深い入力でクラッシュしなくなりました。
- ランナー修正：呼び出しごとのウォッチドッグは、期限後も子プロセスが動いているのを見た場合だけ 142 を返し、それ以外は子プロセス自身の終了コードを保ちます。Gemini（agy）呼び出しは `--timeout` で制限され、Grok は終了コード 125 で再試行しません。
- SKILL.md に、レーン候補を確認するときはローカル上書きが優先されると明記しました。CI は ShellCheck 0.11.0 を固定し、Python 3.9、3.12、3.14 をテストします。
- アップグレード：`npm i -g omnilane@0.60.0`。

## v0.59.0 の新機能

- AA スナップショットが変わったため、アップグレード後はすべてのホストで `omnilane resign` を実行してください。
- AA スナップショット `aa-v4.3.2-2026-10-28-v1` に、Antigravity がホストする Claude Opus／Sonnet 5.5 の採点済み構成を 6 件追加しました（採点済みは計 136 行）。既存スコアとルーティングレーンは変わりません。新しい構成にはホストごとのプローブが必要です。
- ジョブはシグナル送信前にプロセスの同一性とプロセスグループの所属を確認し、安全でないキャンセルを拒否します。`ps` がブロックされている場合は状態不明と報告します。新しい監視メタデータを持たない旧ジョブはこの方法ではキャンセルできません。ライブクローズは期限内で待機し、完了／削除の競合と終了ファイルの書き出しを修正しました。
- ワーカーは入れ子のディスパッチを禁止し、`task.txt` を保持し、追跡対象のプロンプトのコピーを削除します。Codex の work ジョブには workdir 内の専用一時ディレクトリが割り当てられ、検証済みのプロバイダーヘッダーを任意で付けられます。ライブインボックスの処理と Bash 3.2 での失敗時の終了も修正しました。
- `goal status` はインボックス配信後も完了時刻と結果の末尾を保持します。消費済みレコードは最新 200 件だけでなく 14 日間保持されます。
- 長いテキストの JSON エスケープを高速化し、ロケール依存の出力は維持します。ほかに Python 3.9／3.10 でのホスト設定の解析、リトライ診断、自己実行の統計、完了スキーマの検査、再署名時のログインエラー分類も修正しました。詳細は CHANGELOG を参照してください。
- ソース承認は注記付きの署名識別子を保持し、チーム全体の承認プロンプトはその適用範囲を説明します。ネイティブジョブの読み取り処理は、結果の出力中にロックを保持しなくなりました。
- アップグレード：`npm i -g omnilane@0.59.0`。

## v0.58.0 の新機能

- AA スナップショットが変わったため、アップグレード後はすべてのホストで `omnilane resign` を実行してください。
- AA スナップショット `aa-v4.3.2-2026-10-27-v1` に GPT-6.1 Terra の推論レベル別スコアを 6 行追加し、採点済みは計 130 行になりました。Terra を一部レーンの代替候補に追加しましたが、既存スコアと各レーンの第一候補は変わりません。
- 拒否メッセージ、Codex のライブセッション、呼び出し元の識別、結果の正規化、状態ファイルと overlay ファイルの解析に関する不具合を修正しました。一覧は CHANGELOG を参照してください。
- アップグレード：`npm i -g omnilane@0.58.0`。

## v0.57.0 の新機能

- アップグレード後、各ホストのターミナルで `omnilane native-context --install` を一度実行してください。0.56.0 からアップグレードする場合は、AA スナップショットが変わったため、GUI ターミナルで `omnilane resign` も一度実行してください。
- `omnilane native-context --install` は各ハーネス自身の設定が起動時に使うモデルを記録します。ディスパッチが呼び出し元を識別できない場合（例：Codex の読み取り専用サンドボックス）、追加フラグなしで継承型ワーカーにフォールバックします。
- 呼び出し元の身元を読めないことだけが理由で拒否されたレーンのディスパッチは、`--native-context` ファイルが呼び出し元のモデルを明記していれば `--inherit` ハンドオフにフォールバックします。身元を推測することはありません。
- レーンの拒否ごとに `omnilane refusal:` の要約を 1 行出力し、証拠を `$OMNILANE_HOME/refusals/` に保存します。
- `omnilane self-exec record` と `omnilane stats self-exec` で、拒否後にコマンダー自身が行った作業を記録・集計します。
- `codex/gpt-5-4-mini` がスコア表に戻りました（どのレーンにも含まれません）。`routing.yaml` は変更していません。
- `omnilane resign` は advisor ツールが有効でも、正常な Claude セレクターを `model-mismatch` と報告しなくなり、保留されたベンダーの失敗したプローブ出力も保持します。
- アップグレード：`npm i -g omnilane@0.57.0`。

## v0.56.0 の新機能

- 0.55.0 からアップグレードした後は、`run-gemini.sh` が変更されたため、GUI ターミナルで `omnilane resign --vendor gemini` を一度実行してください。
- Gemini タスクの暗黙的な切り詰めを廃止し、macOS など Linux 以外では 180,000 バイト、Linux では 130,000 バイトを超える入力を agy の起動前に rc=2 で明示的に拒否し、`task.txt` に入力全文を保持します。
- クォータの事前確認では、新しい Codex の週間使用量が既定の 90% に達すると、条件を満たすレーンの割り当てを別候補へ切り替え、明示的な指定と既存スレッドの継続は元の経路を維持します。
- 不明なモデル名には登録済みの別名を表示し、`omnilane list` を案内します。
- ライブセッションの呼び出し単位のタイムアウトは、全ターンが完了し、最後の出力が利用可能で、未処理の入力、後続の動作、転送失敗がない場合に限り成功と判定します。
- Grok 4.6 をルーティングから除外し、Gemini 3.6/3.7 Flash の選択肢を configure から削除しました。
- ライブセッションの終了期限処理を修正し、終了期限のテストをクリーンな作業コピーで個別に実行できるようにしました。
- Gemini の advise モードは、認証情報やセッションなどの非公開パスを除き、ディスパッチ先ディレクトリ外のファイルも読めるようになりました。
- アップグレード：`npm i -g omnilane@0.56.0`。

## v0.55.0 の新機能

- 0.54.0 からアップグレードする場合は、AA スナップショットの更新に伴い、GUI ターミナルで一度 `omnilane resign` を実行してください。
- Gemini 4 Argon（High）を評価表とレーンに追加し、Gemini 3.8 Flash の直前に配置しました。Antigravity のみを使うホストでは優先されますが、既存の既定値と他のモデルの順序は変わりません。
- AA スナップショット `aa-v4.3.2-2026-10-14-v1` は 2026-10-18 に運用者が承認しました。各ホストでのトランスポート検証は引き続き必要です。
- バックグラウンドジョブのタイムアウト受領通知とプロセス終了の競合を修正しました。`which-bin` は Python バイトコードキャッシュを書き込まず、読み取り専用を維持します。
- アップグレード：`npm i -g omnilane@0.55.0`。

## v0.54.0 の新機能

- 今後の評価表スナップショット更新では、リクエスト引数と実行ファイルの識別情報が変わらない行の検証結果を自動で引き継ぎます。`omnilane resign` が必要なのは新規・変更行だけです。本版は 0.53.0 のスナップショットを維持します。
- API エラー、タイムアウト、ログイン、クォータ、接続などの環境要因によるプローブ失敗は `omnilane resign --vendor VENDOR` で再試行できます。非対話実行は失敗行ごとに 20 時間待ち、対話実行または `--retry-failed` なら即時に再試行します。署名者の変更は承認しません。モデルや強度の不一致が確定した場合は自動再試行しません。
- ディスパッチ拒否時に、ベンダーと対象行、次に実行する正確なコマンド、GUI ターミナルが必要かどうかを表示します。
- `omnilane doctor` と `omnilane doctor --json` は未検証の各行について、要求・観測した識別情報、失敗理由、プローブ時刻、証拠のパス、次の手順を表示します。証拠の破損時はバックアップの復元や新規プローブの方法も案内します。
- `omnilane resign --daily` の失敗による非ゼロ終了コードや実行中断は、非公開のローカル状態に残り、Telegram がなくても `omnilane doctor` で確認できます。スケジューラーは自動でインストールしません。
- アップグレード：`npm i -g omnilane@0.54.0`。0.53.0 からの更新では再署名は不要です。それ以前の版からは、GUI ターミナルで一度 `omnilane resign` を実行してください。

## v0.53.0 の新機能

- アップグレード後、各ホストで一度、GUI ターミナルから `omnilane resign` を実行してください。評価表スナップショットが `aa-v4.3.2-2026-10-08-v1` に替わり、再署名まですべてのディスパッチが `transport overlay snapshot mismatch` で拒否されます。
- Claude Haiku 5.5 の評価済み設定が 5 行追加されました。max は 43、xhigh は 41、high は 38、medium は 34、low は 29 です。Claude Sonnet 5.5（low）が 36 で復帰し、評価済み設定は合計 120 行になりました。Haiku のモデル ID と強度は確認済みですが、ホスト上の通信経路は未プローブです。
- `taste-final` の第一候補が Claude Sonnet 5.5（xhigh、52）になりました。Haiku 5.5 はスコア上限が低い場合のコーディング、一括処理、一次選別、文章の仕上げの候補に加わります。`fast-agentic` の候補には昇格しません。
- `resign` は指定文の復唱ではなく、新しい 3 桁の加算で応答を確認します。同時に再署名する 2 番目のプロセスは終了コード 50 で止まり、overlay が存在しないか読めない場合は 40 で終了し、ロックファイルを残しません。
- フォアグラウンドの Claude と Gemini のディスパッチは単発実行になり、回答後に常駐セッションのタイムアウトを待って終了コード 124 になる問題を解消します。バックグラウンドのディスパッチは常駐セッションを維持します。
- `jobs close` は 11 秒間を完全に待ちます。ワーカーの終了処理中に閉じるシグナルを再送しても、終了コード 158 で強制終了しなくなりました。
- `jobs rm` と `jobs prune --apply` は、`${OMNILANE_TRASH_DIR:-~/.Trash}` 配下の実行ごとのゴミ箱ディレクトリへジョブを移し、`manifest.tsv` にジョブ ID と元のパスを記録します。完全な削除はオペレーターに委ねます。
- アップグレード：`npm i -g omnilane@0.53.0` のあと `omnilane resign`。

## v0.52.0 の新機能

- アップグレード後、各ホストで一度、GUI ターミナルから `omnilane resign` を実行してください。評価表スナップショットが `aa-v4.3.2-2026-10-02-v2` に替わり、runner スクリプトも変わったため、再署名までディスパッチは拒否されます。
- このスナップショットは Codex の `gpt-5.4-mini` 3 行を外し（ChatGPT アカウントでは Codex が拒否）、GPT-6 Sol と Luna の 12 行を再評価します。`fast-agentic` は GPT-6.1 Sol low を GPT-6 Sol low より前に置きます。
- オペレーター専用の `option.grok-macos-work: unconfined` で、macOS 上の単発 Grok 作業を隔離なしで実行できます。既定はオフで、有効時は各所に表示されます。
- `resign` は再プローブできなかったベンダーの検証済みマッピングを `pending_recheck` として保持し、ホスト設定が壊れていれば終了コード 40 で止まり、ディスパッチが実際に実行するバイナリを固定します。`doctor` はディスパッチが解決した実行ファイルが overlay の固定先と違うと失敗を報告し、インストール済みのスキルと checkout を比較します。
- ジョブに `dead` 状態が加わり、`jobs close` は最大 11 秒待ち、アイドル上限で閉じた live ジョブは結果を保持し、runner のファイルは作成時から非公開です。
- CI は Linux に加えて macOS でも動作チェックを実行します。
- アップグレード：`npm i -g omnilane@0.52.0` のあと `omnilane resign`。

## v0.51.1 の新機能

- アップグレード後、各ホストで `omnilane resign` を一度実行してください。新しいモデルのプローブを取りこぼしたホスト（ssh で再署名した後の Sonnet 5.5 など）は、その行だけをプローブします。Claude、Gemini、Grok のログインに届くよう GUI ターミナルで実行してください。
- `resign` は、このホストで一度もプローブしていない設定を、実行ファイルが変わっていなくてもドリフトとして扱います。`--check` はそれらを列挙して 10 で終了します。応答して失敗したプローブは繰り返さず、署名者チェック、`--approve`、`--trust-adhoc` は変わりません。
- 未プローブの行を残したままインストールした場合は警告し、その行を列挙します。
- アップグレード：`npm i -g omnilane@0.51.1` のあと `omnilane resign`。

## v0.51.0 の新機能

- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。**
  レジストリのスナップショットが `aa-v4.3.2-2026-09-30-v1` に変わります。古い
  transport overlay は読み込まれなくなり、再署名までディスパッチはすべて拒否されます。
- Claude Sonnet 5.5 と GPT-6.1 Sol をスコア化し、2026-09-30 の AA データでレーンを
  コスパ優先で並べ直しました。
- Claude の呼び出し元の身元はセッションのトランスクリプトから読みます（現在のモデルと
  effort。起動フラグはフォールバック。`OMNILANE_AA_CLAUDE_TRANSCRIPT=0` で無効化）。
  途中でモデルや effort を変えたデスクトップのセッションや、`--model default` で
  起動したスケジュールタスクも正しく読み取れます。
- ホスト宣言のネイティブ行：`$OMNILANE_HOME/native-rows.json` に、ホストのサブエージェント
  ツールが実行できるモデル／effort の組を追加します。`native-context --host-rows FILE`／
  `--no-host-rows`。
- アップグレード：`npm i -g omnilane@0.51.0` のあと `omnilane resign`。

## v0.50.0 の新機能

- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。**
  レジストリのスナップショットが `aa-v4.3.2-2026-09-27-v1` に変わります。
- 2026-09-27 の AA データでレジストリを更新：スコアはすべて同じ、AA が速度を再計測し、
  レーンは変わりません。AA が 2026-09-26 に取り下げた GPT-6 Sol と Luna（medium）の
  速度は、新しい `scripts/aa_rebaseline.py fill` で以前の値を引き継ぎます。
- GPT-6 Sol と Luna を検証済み：Codex の上限リセット後、モデル ID `gpt-6-sol`、
  `gpt-6-luna` が `resign` の検証を通過しました。
- マイルストーンとして 0.47 から 0.50 に上げました。
- アップグレード：`npm i -g omnilane@0.50.0` のあと `omnilane resign`。

## v0.47.0 の新機能

- **アップグレード後、各ホストで一度 `omnilane resign` を実行してください。**
  レジストリのスナップショットが `aa-v4.3.2-2026-09-23-v2` に変わります。overlay を
  作り直すまで、モデルの呼び出し元はすべてのレーンで
  `transport overlay snapshot mismatch` により拒否されます。GPT-6 Sol と Luna は
  Codex に届く `resign` でのみ検証され、それまでは各チェーンが後ろの行を使います。
- **GPT-6 Sol と GPT-6 Luna をレジストリに追加**（Sol は max 48 から low 34、Luna は
  37 から 21）。`omnilane configure` のカタログと別名 `GPT-6 Sol`、`GPT-6 Luna` も追加。
- **すべてのレーンをコスパ優先で並べ替え。** 呼び出し元の上限ごとに、その上限で
  届く最良の行に品質が近い中で最も安い行を選びます。品質重視のレーンはほぼ同点の
  ときだけ安い行に替え、スループット系のレーンは許容幅を広く取ります。max の行は
  どのチェーンにも入りません。`hardest-coding` は Astra xhigh、`bulk-mechanical` は
  Opus 5.5 medium、`triage` は GPT-6 Luna high、`fast-agentic` は GPT-6 Sol high が
  先頭です。`scripts/aa_rebaseline.py value` で各チェーンの根拠を確認できます。
- アップグレード：`npm i -g omnilane@0.47.0` のあと `omnilane resign`。

## v0.46.0 の新機能

- **アップグレード後に `omnilane resign` を一度実行してください。** レジストリのスナップショットが `aa-v4.3.2-2026-09-23-v1` に変わり、トランスポートオーバーレイはスナップショットに紐づいています。オーバーレイを再構築するまで、モデル呼び出し元はすべてのレーンで `transport overlay snapshot mismatch` として拒否されます。`resign` がこのホストで Opus 5.5 をプローブするまで、レーンは Opus 5.5 の行を飛ばして次の候補が処理します。
- **Claude Opus 5.5 をレジストリとレーンに追加**しました（AA v4.3.2 で max 58、xhigh 56、high 54、medium 51、low 42）。各レーン自身の測定に基づいて配置しています。`hardest-coding` と `ui-draft` は xhigh、`hard-judgment` と `taste-final` は max が先頭で、その後に xhigh と high が続きます。この 2 レーンで max を入れたのは xhigh より明確に上回るためで、`hardest-coding` では max のスコアが上がらないため入れていません。`consult` の Claude 枠は xhigh、`live-search` の Claude フォールバックは medium になりました。medium で動く Opus 5.5 コントローラーの上限は 51 で、チェーン先頭の行には届きません。新しいエイリアス `Opus 5.5` を追加し、`Opus` は引き続き Opus 5 を指します。数値は `docs/model-capabilities-2026-09.md` にあります。
- **AA の 7 行を新たに採点**しました（gpt-5.3-codex、gpt-5.5-instant、gemini-3.5-flash-lite、gpt-oss-120b、gpt-oss-20b）。これらで動く呼び出し元にも上限が付きます。どのレーンにも入れていません。
- アップグレード: `npm i -g omnilane@0.46.0`、続けて `omnilane resign`。

## v0.45.0 の新機能

- **アップグレード後に `omnilane resign` を一度実行してください。** スコアのレジストリが新しいスナップショットに移り、トランスポートオーバーレイはスナップショットに紐づいています。オーバーレイを再構築するまで、モデル呼び出し元はすべてのレーンで `transport overlay snapshot mismatch` として拒否されます。
- **スコアは Artificial Analysis Intelligence Index v4.3.2 に準拠。** v4.2 と v4.3.2 は別の尺度で、差も一様ではありません（Fable 5.1 max 57 → 53、Grok 4.6 high 51 → 44、Sol high 48 → 42）。そのため 1 行を追加するのではなく全行を再採点しました。上限も変わります。Fable 5.1 max・Fable 5.1 xhigh・Astra max は 53 で並び、これまで `hard-judgment` で何にも届かなかった中程度 effort のコントローラーも届くようになりました。`scripts/aa_rebaseline.py` は保存した AA の抽出ファイルからレジストリを再構築するので、次の指数改訂は再実行で済みます。
- **レーン表は手直しではなく書き直しです。** 各レーンはまず「この種の作業に合う測定」を定め、候補をその測定で強い順に並べます。`hardest-coding` は高難度のターミナルコーディング（Terminal-Bench 4.0、最上位モデルでもまだ飽和していないコーディング評価）、`hard-judgment` は専門家レベルの推論と文書の分析品質の採点、`taste-final` は文書の提示品質の採点、`fast-agentic` は自動化の正確さと 1 ステップあたりの時間、`long-context` はより難しい方の長文脈評価、`ui-draft` は画像理解を見ます。8 つのレーンで第一候補が変わりました。`hardest-coding` は Astra (xhigh)、`bulk-mechanical` と `fast-agentic` は Astra (low)、`ui-draft` は Astra (high)、`taste-final` は Opus 5 (max)、`long-context` は Opus 5 (high)、`coding-overflow` は `live-search` と同じく Grok 4.7 が先頭です。どのチェーンもスコアの範囲を順に下っていくので、コントローラーの上限がどこにあっても、最初に届く候補が届く中で最良の候補になります。Fable max と Astra max はどのチェーンにも入っていません。xhigh が同等かそれ以上で、コストは大幅に小さいためです。数値は `docs/model-capabilities-2026-09.md` にあります。
- **Grok が担当するすべてのレーンに Grok 4.7 を追加**し、Grok 4.6 の前に置きました。4.6 はその後ろに残ります。レーンはこのホストで未検証の候補を飛ばすため、`resign` が 4.7 をプローブするまでは 4.6 が処理します。`--vendor grok` を付けた場合は後ろへ進みません。それまでは `--model grok-4.6` を指定してください。
- **機能していなかったフォールバックを修正。** `claude claude-sonnet-5 high` は旧レジストリでは決してディスパッチできませんでした。プローブ後は解決されます。
- アップグレード: `npm i -g omnilane@0.45.0`、続けて `omnilane resign`。Grok 4.7 を使うには、再署名時に `grok` CLI がログイン済みである必要があります。

## v0.44.0 の新機能

- **自分でパッチした CLI も無人で再署名されます。** 更新のたびにベンダー CLI をパッチして adhoc で再署名するローカルの手順がある場合、これまでは署名者チェックがそのような更新をすべて `--approve` 待ちで止めていました。ベンダーごとに一度 `omnilane resign --trust-adhoc VENDOR` を実行すれば、同じインストールディレクトリ内の adhoc な更新は同一署名者の更新と同じく毎日の `omnilane resign` で自動的に再署名されます。未署名の実行ファイル、別ディレクトリの adhoc、ほかのベンダーは引き続き停止して確認を求めます。信頼はオーバーレイに記録され、以後どのベンダーの再署名でも保持され、モデルが実行しない運用者の操作です。4 ベンダーすべてに対応。
- **ログイン期限切れは「再試行」ではなく「ログインしてください」と表示。** `Failed to authenticate`、`OAuth session expired`、`Invalid API key`、`Unauthorized`、`401` はそのベンダーをプローブ不能として扱い、保留メッセージは先にログインするよう案内します。
- アップグレード: `npm i -g omnilane@0.44.0`。0.42.x からの場合は `omnilane resign --record-signers` も一度実行してください（0.43.0 の説明を参照）。

## v0.43.1 の新機能

0.43.0 ではなくこちらをインストールしてください。0.43.0 では `build_overlay.py` と `probe.py` が Python 3.9 でインポートに失敗し、そのバージョンでは初回インストールのオーバーレイ作成と `omnilane resign` が動きませんでした。ほかに変更はなく、下の 0.43.0 の説明はすべてそのまま当てはまります。アップグレード: `npm i -g omnilane@0.43.1` の後、一度だけ `omnilane resign --record-signers`。

## v0.43.0 の新機能

10 日間で 0.42.x はすべてのモデル呼び出し元を 4 回拒否しました。いずれも omnilane が制御できない事実が原因です。ランチャーの名前変更、再署名なしで変更された runner スクリプト、同じ週に 4 つのベンダー CLI が自己更新、effort を記録しない Codex オートメーション。どれも「何もディスパッチできない」になりました。このリリースは、それぞれをより狭く、説明のつく結果に変え、もっともよくあるものは自動で修復します。

- **ベンダー CLI が更新された? `omnilane resign`。** 変わった箇所を見つけ、そのベンダーだけを再プローブし、結果を確認し、差し替え、実ディスパッチ 1 件で確かめ、失敗すれば古いオーバーレイに戻します。新しい実行ファイルが同じコード署名チームを持ち同じ場所にある場合だけ**無人で**再署名し、それ以外は実行すべき `--approve` コマンドを表示して止まります。`omnilane resign --record-signers` を一度実行し、`omnilane resign` を毎日スケジュールすれば、CLI の更新はあなたの問題ではなくなります。Codex の実際の自己更新（0.155.0 → 0.155.1）で検証済み: 承認なし、マッピングはすべて維持、終了コード 0。
- **拒否がモデルに次の行動を伝える。** 拒否されたディスパッチはすべて `failed_gate`、`reason`、`next_command`、`required_caller_effort`、そして `eligible_lanes`（その呼び出し元がいま*届く*レーン）を持ちます。
- **effort の記録が無い場合は拒否ではなく範囲を絞る。** Codex のハートビートオートメーションは、すべてのレーンで拒否される代わりに、そのモデルの最低スコアに制限されます。安いレーンは動き続け、高いレーンは必要な effort を示します。
- **アシスタント自身のサブエージェント。** `omnilane native-context` が、これまで手書きだった capability ファイルを生成します。`omnilane route --inherit` は呼び出し元の複製であるワーカーを計画します。外部 CLI なし、オーバーレイなし、呼び出し元を識別できないときでも動作し、そのレーンのターゲットモデルでは*ない*と正直に記されます。Claude Code と Codex デスクトップで端から端まで実行済み。
- **Codex: ツール呼び出し 1 回につき omnilane コマンドは 1 つ。** `omnilane whoami; echo $?` は識別できず、`omnilane whoami` 単独なら識別できます。拒否メッセージがそう案内するようになりました。
- **doctor は場所が変わった CLI を検出**（新しい版が古いファイルの隣に入る場合）し、オーバーレイがまったく無い場合は手順付きで警告します。
- **スキルとチュートリアルを書き直し。** スキルはモデルが順にたどる 5 ステップの手順になり、この README はアシスタントに omnilane を運転させるまでを順に案内します。
- **制限。** 無人再署名は macOS のコード署名に依存します。Linux、および未署名またはローカルで改変された CLI では、更新のたびに `--approve` を求めます。`--inherit` は Grok Build 内では未実行で、Antigravity はサブエージェントツールを提供していません。詳細は [CHANGELOG](CHANGELOG.md)。
- **アップグレード。** `npm i -g omnilane@0.43.0` の後、一度だけ: `omnilane resign --record-signers`。

## v0.42.9 の新機能

- **ランチャー経由の Codex デスクトップ。** ChatGPT.app が codex-profile-switch 経由で
  app-server を起動するとプロセス名は `codex-modified` になります。0.42.8 は `codex` という名前
  だけを探していたためこれを素通りし、そのスレッドからの dispatch はすべて
  `missing-caller-context` で拒否されていました。この名前を認識するようになりました。
  同じディレクトリの `codex-code-mode-host` は引き続き CLI とは見なしません。
- **実機での受け入れ。** 2026-09-13、ランチャー経由の Codex デスクトップのスレッドで `whoami` が
  終了コード 0 で `codex/gpt-5-6-sol-medium (score 46)` を `codex-modified` プロセスから読み取りました。
  更新は `npm i -g omnilane@0.42.9`。

## v0.42.8 の新機能

- **Codex の現在ターンの身元。** `app-server` は起動時のモデル・強度を常に無視します。
  それ以外の Codex は明示的な `-m` / `--model` / `-c model=...` / `--config` を維持し、
  モデル指定がない場合（プロファイルのみを含む）は現在ターンの記録を使います。
  TOML のモデル指定には Python 3.11 以降が必要です。
- **曖昧なら拒否。** 現在のプロセス環境と Codex 直下の子プロセスの初期環境に、同じ UUID 形式の
  `CODEX_THREAD_ID` が必要です。記録は `$CODEX_HOME/sessions`（既定 `~/.codex`）から
  `rollout-*-<スレッド>.jsonl`、再開後は `rollout-*-<スレッド>_<セッション>.jsonl` として探し、
  最後に書き込まれたものを読み、`session_meta.id` が一致する必要があります。最後の `turn_context`
  にはモデル・強度・ターン ID が必要です。その後に**同じターン ID** の `task_complete` /
  `turn_complete`（読み取り時の別名）/ `turn_aborted` があれば古い身元として拒否し、
  両方のターン ID と、その記録が最後に書かれてからの経過時間を示します。
- **Codex サンドボックスでの拒否。** 祖先検索は従来どおり先に実行します。`CODEX_SANDBOX=seatbelt`
  で失敗した場合、`whoami` はプロセス検査、`~/.omnilane` への書き込み、ネットワーク接続に
  サンドボックス外での再実行が必要だと案内します。
- **追跡可能性と互換性。** JSONL は逐次読み込み、メッセージ本文を診断に含めません。
  `whoami` はスレッドとターン ID を表示します。設定既定値・モデル一覧・アーカイブ・他の会話は
  代用しません。他社 CLI、明示・継承した身元、人間の宣言の優先順位は変更しません。
  `OMNILANE_AA_CALLER_FROM_PROCESS=0` は両方の読み取りを無効にします。
- **テストの環境分離。** テストはディスパッチ元のワーカーから `OMNILANE_AA_*` を
  引き継がなくなりました。ワーカー内で実行すると、承認者の身元と転送オーバーレイの
  ハッシュ固定が各フィクスチャ自身の人間宣言を上書きし、6 件が失敗していました。
- **実機での受け入れ。** 2026-09-12 に Codex デスクトップで実測：新規スレッドと、
  元の記録が前日で止まっていた再開スレッドの両方で `whoami` と
  `dispatch.sh --dry-run` が終了コード 0、`codex/gpt-6-astra-xhigh (score 54)` と
  `"allowed":true` を返し、ジョブは作成されませんでした。
  更新は `npm i -g omnilane@0.42.8`。

## v0.42.7 の新機能

- **モデルのセッションは識別ファイルなしでディスパッチできます。** `--caller-context` が無い場合、dispatch はプロセスツリーを遡って最も近いベンダー CLI を見つけ、その起動時のモデルと effort を読み取ります。これまで omnilane のチェックアウト外のセッションは `missing-caller-context` で止まり、判断をオペレーターに差し戻していました（2026-09-08 と 2026-09-10 に 3 件）。
- **`omnilane whoami`** はその識別情報を caller-context ファイルとして出力し、読み取れない場合は理由（`--effort` 未指定、モデルエイリアス、Claude のその effort に non-reasoning 行しか無い）を示します。推測はしません。
- **手書きファイルより偽りにくい。** ゲートは caller-context ファイルの形式しか確認せず、実際に動いているモデルと一致するかは見ていません。起動フラグはモデルではなくハーネスが設定し、セッションごとに判定されます。同じモデルでも `high` と `max` なら上限は 52 と 54 です。
- **明示指定が優先。** `--caller-context` ファイル、ワーカーが継承する環境、`--operator-asserted-human` はいずれも自動読み取りより優先します。`OMNILANE_AA_CALLER_FROM_PROCESS=0` でファイルのみの契約に戻せます。
- **拒否メッセージが出口を示します。** `missing-caller-context` と再試行の拒否は `omnilane whoami` を案内します。
- **`omnilane --version` が正しくなりました。** 0.42.6 では `VERSION` が 0.42.5 のままでした。
- **アップグレード。** npm 公開後は `npm i -g omnilane@0.42.7` を実行してください。

## v0.42.6 の新機能

- **「検証済み」が、どう検証されたかを示すようになりました。** 各 overlay マッピングは `evidence_tier` を持ちます。`billed-model` はプロバイダー自身が課金対象のモデル名を返した場合（claude、grok）、`client-echo` は CLI が自ら送信したモデルを記録した場合（codex、agy）、`selector-only` は CLI がセレクターを受け付けただけの場合です。`client-echo` は CLI が控えた注文書、`billed-model` はプロバイダーが発行した領収書です。
- **報告するだけで、拒否はしません。** ディスパッチは従来どおり `runtime_verified` のみで判断するため、ティアが低くても動いていたレーンが拒否されることはありません。3 つのティアすべてで判定が変わらないことをテストで保証しています。
- **ティアはベンダーではなく証拠に従います。** 本リリース以前のプローブは `selector-only` として再判定され、課金モデルを返すようになった CLI はコード変更なしに昇格します。
- **`omnilane doctor` が内訳を表示**し、再プローブすべきベンダーを名指しします。
- **overlay は実際に実行されるバイナリを固定します。** 従来はパスが `build_overlay.py` に直書きされ、使われていないバージョンを黙って指していました。実際には claude `2.1.266` が実行されているのに、overlay は `2.1.263` をハッシュしていました。
- **失われた 3 レーンを検出。** `gpt-5.4-mini` は 2026-09-07 のプローブでは通っていましたが、現在は HTTP 400（ChatGPT アカウントの Codex では非対応）を返します。署名済みの overlay はレーンが上流で失われても気付きません。該当の 3 構成は理由付きで `unproven[]` に移り、マッピングは 46 件になりました。 現在のスナップショット `aa-v4.3.2-2026-10-02-v2` では、3 行とも権限を持たない `unknown_configs` に移し、設定メニューの別名とプローブ候補も削除しました。他のスコアと順序は変わりません（採点行 117 -> 114、Codex 57 -> 54）。スナップショット ID が変わったため、すべてのホストで `omnilane resign` を実行する必要があります。詳細：`docs/reports/aa-rebaseline-2026-10-02-v2.md`。
- **アップグレード。** npm 公開後は `npm i -g omnilane@0.42.6` を実行してください。

## v0.42.5 の新機能

- **1 つの CLI 更新が全ベンダーを止めることはなくなりました。** overlay の evidence に `vendor` タグを付与でき、タグ付きエントリのハッシュ差異やファイル消失は当該ベンダーのみを `unknown-target-runtime` に降格させます。タグなしの evidence は従来どおり全体を fail-closed にします。
- **`omnilane doctor` が overlay を読み込みます。** 新しい `transport-overlay` チェックは失敗時に該当ファイルとベンダーを示し、成功時はベンダーごとの検証済みマッピング数を報告します。
- **プローブが判定を記録します。** `probe.py` は課金された `modelUsage` で Claude の応答を判定し、CLI が不明な `--effort` を既定値へ黙って置き換えた場合を失敗とします。`build_overlay.py` は不合格のプローブに署名せず、overlay の `unproven[]` に記録します。
- **再構築ツールをバージョン管理下へ。** `build_overlay.py` と `probe.py` は `scripts/lib/` に移り、`--root` を受け取ります。
- **アップグレード。** npm 公開後は `npm i -g omnilane@0.42.5` を実行してください。

## v0.42.4 の新機能

- **クイックスタートが実際に動くようになりました。** `omnilane route` は「誰が依頼しているか」を必要としますが、60 秒クイックスタートにその記載が無く、新規インストールでは案内無しに `missing-caller-context` で拒否されていました。今は `OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` で人間の操作者を一度宣言し、モデル呼び出し元が代わりに渡すものも説明します。
- **コマンドリファレンス。** `dispatch.sh` の書式に `[--caller-context FILE | --operator-asserted-human]` を追加しました。

## v0.42.3 の新機能

- **ドキュメントのみの更新。** ルーティング、スコア、ゲート、ランナーの動作は変更していません。
- **`--caller-context` をクイックリファレンスに明記。** ディスパッチのコマンド書式に追加し、モデル呼び出し元がこれを渡さない場合はジョブ生成前に `missing-caller-context` で拒否されることを明示しました。
- **caller-context の完全な例。** 凍結 exact-AA 下方ゲートの節に、そのまま使える JSON 例を追加し、拒否されてからではなく最初のディスパッチ前に作成するよう記載しました。
- **effort は推測せず調べる。** ハーネスがモデル名のみで effort を示さない場合、自分の祖先プロセス連鎖をたどって正確なフラグを読み取ります。同名プロセスの先頭ではなく連鎖を照合してください。最低スコア行の宣言は取得できなかった場合の代替であり最初の手段ではありません。不必要に低い上限はレーンを黙って閉じます。
- **二つの拒否コード、二つの対処。** `missing-caller-context` はファイル未指定、`runtime-mapping-unverified` は対象にホストローカルの検証済みセレクタが無いことを意味し、実証拠に基づく `--transport-overlay` 項目で解決します。凍結レジストリの編集では決して解決しません。
- **アップグレード。** npm 公開後に `npm i -g omnilane@0.42.3` を実行します。既存のリポジトリシンボリックリンク導入はチェックアウトを更新し `omnilane --version` を確認すれば、再インストールは不要です。

## v0.42.2 の新機能

- **Grok の推論強度を CLI に渡します。** 明示的な `low`、`medium`、`high`、`xhigh` は `--reasoning-effort` で渡され、Grok 4.6 の既定ルートは `high` を選択します。
- **証拠に基づくローカル対応付け。** ホストローカルの overlay で正確な CLI セレクター契約を検証し、固定 AA スコアや承認済み registry SHA は変更しません。対応付けの欠落・誤りは引き続き拒否し、live ACP の明示的な強度指定も検証完了まで拒否します。
- **更新。** npm 公開後に `npm i -g omnilane@0.42.2` を実行します。既存の repo-symlink インストールは checkout を更新し、再インストールせずに `omnilane --version` を確認できます。

## v0.42.1 の新機能

- **CI フィクスチャの修復。** 完全な Python discovery では、旧 routing／Grok readiness テストに synthetic-human caller を明示します。production の missing-identity 拒否、承認済み registry SHA、下方向スコア検査、retry lineage、skip assertion は変更しません。
- **移植可能な lineage 証拠。** encoded-effort Gemini spy は移植可能な Python インタープリター選択を使い、正確な `--model gemini-3.8-flash-high` の組を検証します。AA の内訳は scored target 78、scored reference-only 1、unknown configuration 10 のままです。
- **パッチ版への更新。** npm 公開後は `npm i -g omnilane@0.42.1` を実行できます。既存の repo-symlink インストールでは checkout を更新して `omnilane --version` を確認し、意図的に再配線する場合以外は `./install.sh` を再実行しません。GitHub release と npm 公開は別です。

## v0.42.0 の新機能

- **ネイティブ優先実行。** `--executor auto` は、ホストが完全一致する互換 capability context を渡した場合だけ caller 所有のネイティブエージェントを使い、それ以外は同じ vendor／model／effort の CLI 経路を維持します。ネイティブ handoff は未完了の作業であり、完了結果ではありません。
- **凍結 exact-AA 下方委任。** 同梱の AA v4.2 policy は provider 試行ごとに現在の caller と継承 ceiling を検査し、正確な child context を作り、retry 時も再検証します。78 個の採点済み構成は policy 入力であり、すべてが実行可能という意味ではありません。
- **明示的なネイティブ再利用。** 既存 Codex エージェントの再利用には caller が確認した idle 状態、context 保持への同意、runtime の完全一致が必要です。容量不足時に new-agent 要求を暗黙に再利用へ変更しません。完了記録は上流モデル identity の認証や cold-start 容量保証でもありません。
- **Codex 完了継続確認。** `scripts/completion-wakeup.py` は controller thread と job allowlist を結び、scheduler 登録、終端イベントの poll、delivery と acceptance を別々に記録します。これは定期 heartbeat polling であり、即時 push ではありません。
- **パッケージと更新。** npm tarball は AA policy、native／AA／wakeup helper、公開 protocol 文書を含みます。npm 公開後は `npm i -g omnilane@0.42.0` を実行できますが、GitHub release だけでは npm 公開済みとは限りません。

## v0.41.1 の新機能

- **Astra の既定値を xhigh に変更。** `hardest-coding` と `hard-judgment` の Astra は `xhigh` が既定値です。必要な場合は `--vendor codex --effort max` を明示できます。プロバイダーの順序と他モデルの推論強度は変更しません。CLI サブスクリプション枠の節約を実測したという主張ではありません。

- **Python 3.9 互換性。** Agy のワークスペースポリシーの準備・終了処理で `Path.lstat()` を使い、シンボリックリンク、inode、同時置換の保護を維持します。
- **隔離した CI テスト設定。** strict doctor の検証にプラグイン有効化とディレクトリソース設定を追加します。設定の欠落、無効化、パス不一致は引き続き失敗します。
- **移植可能なオフライン CI テスト設定。** 操作者の HOME への依存をなくし、移植可能な権限モード検査を使い、実際のプラットフォームに合わせて Linux／macOS のライブ実行制限を検証します。
- **Bash 3.2 での Gemini スレッド。** 空のスレッド引数の展開を保護し、`set -u`、値がある場合の再開引数、既存のモードと権限ポリシーを維持します。
- **時間制限付きの Codex ライブ終了。** FIFO のバックプレッシャーや部分書き込みでもバイト順序と未送信の末尾を保持し、終了時に制限時間内で転送します。実行プロセスが先に終了した場合も、受理済みで未転送の入力は保持して失敗を報告し、黙って破棄しません。他のプロバイダーの転送経路は変更しません。
- **npm 公開後の更新。** `npm i -g omnilane@0.41.1`、または checkout 更新後に `./install.sh` を実行してください。npm は別途公開され、GitHub リリースは npm での提供開始を意味しません。

## v0.40.0 の新機能

- **モードの区別と Grok ウェブ機能の修正。** advise は読み取り専用と対応するネイティブ検索、work は明示した `--workdir` 内の変更とツールネットワーク無効化、sysops は毎回明示する完全アクセスです。Grok 1.0.13 の完全な単発 `plain` advise 経路で検索、ページ取得、書き込み拒否を検証しました。macOS work と制限付きライブの起動前ガードは維持します。
- **Codex と Grok の明示的なライブセッション。** Codex work と Grok sysops のジョブは `--background --live` で追加入力と明示的な終了が可能です。Codex／Grok の自動ディスパッチは単発のまま、Claude／Gemini は既存の自動ライブ動作を維持します。Grok advise は ACP に強制可能な読み取り専用境界がないため `--live` を拒否します。
- **有界で観測可能な終了処理。** EOF 対応の能力プローブ、ジョブごとの不変 worker スナップショット、インタープリター／SHA の来歴、終了期限、プロセスグループのクリーンアップにより、停止したライブジョブを制限します。OS サンドボックス分離を意味するものではありません。
- **AA に基づくモデル網羅。** 12 レーンの既定値に Fable 5.1、GPT-6 Astra、Gemini 3.8 Flash を反映し、既存ベンダーと明示的モデル上書きは維持します。日付付き AA v4.2 スナップショットは 643 件のランキング設定を記録しますが、カタログ掲載は実行時サポートの保証ではありません。
- **アップグレード。** `npm i -g omnilane@0.40.0` を実行するか、checkout を更新して `./install.sh` を再実行してください。

## v0.33.0 の新機能

- **4 ベンダー対応スレッドディスパッチ。** `--thread NAME` はベンダー、
  モデル、effort、workdir を固定し、Claude、Codex、Grok、Gemini の会話を
  フォアグラウンドまたはバックグラウンドの単発ジョブ間で継続します。
  direct-API ベンダー、`exec`、ライブモード、固定値の不一致は終了コード 2 で停止します。
- **スレッド状態の管理。** `jobs.sh threads`、`threads show NAME`、
  `threads rm NAME` でローカル状態を一覧、表示、削除できます。

## v0.32.0 の新機能

- **AA 2026-09 スナップショットで全ルーティングを再評価。** Fable 5.1 と Gemini 3.7 Flash がデフォルトに入り、数値は新しい日付付き文書に集約しました。
- **モデルカタログを現在の CLI に同期。** Fable 5.1 を追加し、agy から消えた Gemini 3.5 Flash を削除し、投票ランナーも更新しました。
- **Opus 5 は引き続き利用可能。** `long-context` に残り、`routing.local.yaml` で任意のレーンを上書きできます。

## v0.31.0 の新機能

- **ゴール予算はデフォルトで無制限。** `budget_jobs` と `budget_seconds` は JSON `null` として保存され、`unlimited` と表示されるようになりました。従来の暗黙的な 8 ジョブと 900 秒の上限は廃止され、`--budget-jobs N` または `--budget-seconds S` を指定した場合にのみ厳格な上限が有効になります。同一失敗のヒューズは予算ではなく、デフォルトで引き続き有効です。
- **パイプ経由のゴール状態表示を修正。** `omnilane goal status` は、出力先がパイプを早期に閉じた場合でも `BrokenPipeError` を発生させず、終了コード 0 で終了します。これにより、`pipefail` の環境でも `| head` と `| grep -q` が正常に動作します。

## v0.30.0 の新機能

- **ゴール台帳。** `omnilane goal open` はジョブ数と経過秒数がデフォルトで無制限のゴール台帳を作成します。`goal dispatch` は各ジョブの実行前に呼び出し元が指定した上限と、デフォルトで有効な繰り返し失敗のヒューズを確認します。`goal note` は呼び出し元の記録を残し、`goal status` は予算とジョブごとの記録を表示し、`goal close` は `goals/<id>/report.md` を書き込みます。
- **ループは呼び出し元が担当。** ゴールを開いたセッションまたは利用者が選択、ディスパッチ、確認、クローズを行います。omnilane は組み込みの計画モデルを実行しません。
- **doctor チェック。** `omnilane doctor` はゴールオーケストレーションをチェックします。

## v0.21.0 の新機能

- **セッションモードを明示的に選択。** `dispatch --live` で常駐セッションを必須にするか、`--single-shot` で単発ジョブを強制できます。ライブセッション非対応ベンダーでは `--live` が即時に失敗し、対応ベンダーを表示します。
- **Gemini がライブメールボックスに参加。** Gemini は `agy` ストリームプロトコルを介し、Claude と並んで常駐ライブジョブを実行できます。
- **ライブジョブのアイドル上限。** `--idle-timeout N` は放置されたライブセッションを自動で閉じ、終了理由とタイムアウトを `meta.json` に記録します。

## v0.20.0 の新機能

- **フォアマン完了インボックス。** バックグラウンド dispatch の完了時に非公開の
  完了レコードを書き込み、同梱の Claude Code プラグインが一致するレコードを
  フォアマンの次のプロンプトへ届けます。出力末尾はプロンプト注入対策済みで、
  制御文字と `U+2028`／`U+2029` を除去し、ワーカー出力をインデントしたデータ
  として枠付けます。
- **インストール可能な Claude Code プラグイン。**
  `.claude-plugin/marketplace.json` は自己参照 source を使い、公開 npm tarball
  には `hooks/`、`skills/`、`.claude-plugin/` も含まれます。
- **Claude のライブメールボックス。** 常駐バックグラウンド Claude ジョブは
  実行中にメッセージを受け取り、`events.jsonl` を記録します。操作は
  [📬 ライブメールボックス](#-ライブメールボックス) を参照してください。
  他ベンダーは `stderr` と `mode-notice.txt` の通知付きで明示的に単発実行へ
  フォールバックし、`jobs.sh wait` は `done exit=N` で完了します。
- **フォアマンのセッション識別。** `SessionStart` hook は Claude `session_id` を
  PID と開始時刻へ結び付け、PID 再利用にも安全です。dispatch は親プロセスを
  たどって `foreman_session` を `meta.json` と完了レコードへ記録します。
  インボックスはセッション一致を優先し、旧レコードでは `workdir` に
  フォールバックするため、同一リポジトリ内の複数フォアマンが互いの通知を
  取得しません。

## v0.15.0 の新機能

- **Codex の進捗証跡をストリーミング保存** — `codex exec --json` が JSONL イベントを
  `out.txt.progress.log` へ逐次書き込むため、タイムアウト時にも最後に到達した手順を残せます。
  `out.txt` と Jobs の表示は変わりません。
- **証拠に基づくタイムアウト診断** — タイムアウト自体では原因を特定できないことを明示し、
  三段階の確認手順と、空の進捗ログが Codex の未進行を示す証拠ではないことを案内します。
- **rollout 記録への直接パス** — 最初の進捗イベントの `thread_id` から対応する
  `rollout-*.jsonl` の絶対パスをタイムアウト出力に表示し、中断された会話履歴を確認できます。

## v0.14.0 の新機能

- **根拠に基づくルーティング提案**：`jobs recommend` と MCP `jobs_recommend` は公開ジョブメタデータだけを読み、ルーティングを自動変更しません。
- **任意の実動プローブ**：`doctor --probe V` と MCP `provider_probe` は明示された場合だけプロバイダーを呼び出し、応答本文を報告しません。
- **Live Board の履歴検索・絞り込み・エクスポート**：直近 50 件を対象に、表示中の公開メタデータだけを出力します。
- **固定品質／コストベンチマーク**：`omnilane benchmark` は既定で dry-run、実呼び出しには `--run` が必要です。
- **厳格なインストール検証**：CI で隔離された `doctor --strict --json` を実行し、macOS／GNU `stat` の権限判定差も修正しました。

## v0.13.0 の新機能

- **`long-context` を AA-LCR で順序付け** — Artificial Analysis の長文脈推論
  ベンチマークで、まさにこのレーンの仕事を測るものです。Gemini 3.1 Pro が両方の
  フォールバックを上回るため、その一番手は「未見直し」から「根拠あり」に変わりました。
- **このレーンの旧来の助言は逆で、削除しました。** 従来は多段の統合を Claude 候補へ
  回すよう促していましたが、根拠は前世代モデルの二次情報でした。一次情報の現行世代
  データでは Claude が三候補中もっとも弱く、フォールバックを入れ替えて GPT-5.6 Sol
  (high) が Claude Opus 5 (high) の前に来ます。
- **`release-audit --require-tag` が GitHub リリースのないタグを指摘します。** 失敗
  ではなく警告で、`gh` が無い場合やオフラインではスキップするため CI でも動作し、
  直近のタグのみを見ます。
- **範囲の注記:** AA-LCR は 10k〜100k トークンの文書で実施されるため、長文の統合品質
  は決まりますが 1M での挙動は何も決まりません。GPT-5.6 Luna は同表の首位でしかも
  はるかに安価ですが、**意図的に昇格させていません** — このレーンの本命は 1M の走査で、
  ベンチマークがそこまで届かないからです。

## v0.12.0 の新機能

以下は当時のリリース記録です。現在の三モード契約と 0.40.0 の独立した完全アクセス sysops 政策は[モード](#-モード)を参照してください。

- **`hardest-coding` の Sol を `max` から `xhigh` へ** — AA の努力度別 Coding Index
  では、Sol の xhigh が自身の max も Claude の全ティアも上回り、コストは約 3 分の 1
  少ない。この種の作業では xhigh を超えた努力度は正確さではなく考えすぎを買う。
- **`fast-agentic` の第一候補が GPT-5.6 Luna に**、Gemini 3.6 Flash は第二候補へ。
  Luna は AA の Agentic Index で Flash を大きく上回り、2026-07-30 の値下げ後は
  タスクあたりコストがごく僅か。Flash に残る優位はスループットのみ — レイテンシ律速の
  ループならローカル設定で先頭に戻すこと。
- **レーンのコメントから数値を排除。** `routing.yaml` は各順序の「理由」だけを述べ、
  スコア・価格・スループットは取得日とともに `docs/model-capabilities-2026-09.md` に
  集約。数値が古くなってもルーティング表の編集は不要になった。
- **value プロファイル**を `routing.local.yaml.example` に追加 — Intelligence Index
  約 1 ポイントと引き換えに、タスクあたりコストを 30〜40% 削減。
- **`--mode sysops` を追加** — ベンダーのサンドボックスを外した `work`。サンドボックスが
  拒否するサービス操作向けです。ワーカーにマシン全体へのアクセスを与えるため、
  ディスパッチごとの指定のみで、レーンの既定値にはできません。
- **価格とベンチマークを更新**(2026-07-30 の OpenAI 値下げ反映)。あわせて AA の
  Coding Index が Coding Agent Index **ではない**ことを明記 — 構成要素は全く別物だが
  数値が近接する。

## v0.11.0 の新機能

- **Live Board が 5 言語で読めます** — 英語・日本語・韓国語・繁体字中国語・簡体字
  中国語。初回はブラウザの言語に従い、ヘッダーの切り替えで上書きでき、選択は
  ローカルに記憶されます。見出し、検索プレースホルダー、フィルターボタン、空状態と
  エラー状態、コンテンツマーカー、スクリーンリーダーが読み上げる `aria-label` まで
  対象で、`<html lang>` も選択に追従します。
- **ジョブ状態も翻訳しますが、参照側は壊しません** — `state-` の CSS クラスは元の値
  のままなのでステータス色は変わらず、検索インデックスは両方の表記を保持するため、
  `running` でも訳語でも同じジョブに一致します。
- **ルーティング変更なし。** ディスパッチ動作は v0.10.4 と同一です。

## v0.10.4 の新機能

- **`long-context` がマルチホップ作業を誤ったモデルに向けなくなりました** — この
  レーンは長文*統合*を名乗りながら Gemini を第一候補にしていましたが、公開されて
  いる 1M トークンのマルチニードル評価では Claude が約 3 倍のスコアを示し、Gemini
  が強いのはシングルニードル検索です。レーンの説明を走査と検索に改め、複数箇所を
  またぐ統合には Claude 候補を案内します。順序は意図的に据え置き — 根拠が二次情報
  であり、前世代モデルの測定に基づくためです。
- **Coding Agent Index を数値として引用しなくなりました** — 同一モデルがバージョン
  とハーネス次第で 80、78、67 と読み取れます。今後は順序の参照のみに用い、観測値
  ごとの出所を記録しています。
- **`taste-final` に文章特化の根拠を追加** — 従来は散文を測らない汎用・エージェント
  指標のみで順序を決めていました。EQ-Bench Creative Writing v3、EQ-Bench Longform、
  Lech Mazur の 3 ボードを、いずれも公開元から直接取得して追加しました。
- **努力度ごとのコストとスループットを追加**。既定が `xhigh` である理由を示します:
  `max` と同じ指数スコアを、1 タスクあたり 30-53% 安く得られます。

## v0.10.3 の新機能

- **5 言語すべての README を再構成** — 冒頭で「これは何か、なぜ欲しくなるのか」を
  まず説明し、バージョン履歴は導入部を分断せず最下部にまとめました。さらに FAQ を
  新設し、繰り返し寄せられた疑問に答えています:サブスクは全部必要か、コードは
  どこへ送られるか、なぜ Fable 5 がデフォルト表に無いのか、なぜ `max` ではなく
  `xhigh` なのか、CLI が無いときはどうなるか、ワーカーはファイルを編集できるのか。
- **修正: プラグインマニフェストのバージョンが古いままだった** — `plugin.json` と
  `.claude-plugin/plugin.json` が 0.10.1・0.10.2 リリース後も `0.10.0` を表示して
  いたため、プラグインのインストールで誤ったバージョンが出ていました。
- **修正: `routing.local.yaml.example` が退役モデルを指していた** — スタータープロ
  ファイル内の `claude-opus-4-8` をすべて `claude-opus-5`(レーンに応じた努力度付き)
  に、Gemini 3.5 Flash 候補を 3.6 Flash に更新し、0.10.0 以降のデフォルトと揃えました。
- **Intelligence Index の数値を出典に照合して訂正**
  (`docs/model-capabilities-2026-09.md`):パーセントではなく指数ポイントです。
  AA-Briefcase / GDPval-AA v2 の比較を追加し、デフォルトと逆向きの二つの結果も
  記録しました:事実知識では Fable 5 が、プレゼン品質では GPT-5.6 Sol が上回ります。

## v0.10.2 の新機能

- **`hardest-coding` と `hard-judgment` の Claude 努力度を `max` から `xhigh` へ**。
  Claude Opus 5 に関する Anthropic の文書化された指針に合わせました:コーディングと
  エージェント作業は `xhigh` から始め、それ以外の知能を要する作業の下限は `high`、
  `max` は正確性がコストに優先する場合に限る、というものです。戻す場合は
  `omnilane configure set <lane> "<spec>"` を使ってください。
- **CHANGELOG の壊れた比較リンクを 2 件修正** — 公開されなかった `v0.10.0` タグを
  指していました。

## v0.10.1 の新機能

- **デフォルトルーティングに `claude-opus-5` を追加**。`hard-judgment` と
  `taste-final` の第一候補となり、最難関のコーディング作業でもフォールバックとして
  利用できます。
- **`omnilane configure` を全 13 プロバイダーへ拡張**。選択可能なモデルは 106 件で、
  Codex、Claude Code、Grok Build、Antigravity の最新カタログに加え、検証済みの
  OpenRouter／OpenCode ショートカットを収録しています。`c` によるカスタムモデル ID の
  入力も引き続き利用できます。

<details>
<summary>過去のリリース(v0.10.0 以前)</summary>

## v0.10.0 の新機能

- **Gemini 3.6 Flash を既定に** — `fast-agentic`・`triage`・`bulk-mechanical`
  の gemini 候補(および `Gemini Flash` エイリアス)を Gemini 3.6 Flash に更新。
  出力トークンが減り、出力単価も下がり、Artificial Analysis 計測の出力速度は首位です。
- **エビデンス再監査** — ルーティングのコメント、モデル能力ノート、Gemini
  価格表を公式ソースに合わせて更新。

## v0.9.1 の新機能

- **修正**: `configure set` が `routing.local.yaml` の手書きコメントを削除しなく
  なりました。書き換えるのは自身のスタンプ行と置き換え対象のレーンだけです。

## v0.9.0 の新機能

- **OpenAI 互換の direct-API ベンダーを 5 つ追加** — `deepseek`、`zai`(GLM)、
  `mistral`、`groq`、`cerebras` が `openrouter` と同じく CLI 不要のレーンに
  (curl と `<VENDOR>_API_KEY` だけ)。`lib/common.sh` のレジストリに 1 行で
  追加でき、モデル能力の比較は [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md) を参照。
- **Fish シェル補完** — `omnilane completion fish | source`。

## v0.8.3 の新機能

- **MCP サーバー** — `omnilane mcp` は依存ゼロの stdio MCP サーバーを起動し、
  MCP 対応ホスト(Claude Code、Codex、Gemini CLI、Cursor、OpenCode など)が
  スキルなしで omnilane を発見・呼び出しできます:ツールは `route`、
  `jobs_status`、`jobs_result`、`list_lanes`。`route` は読み取り専用の
  advise がデフォルトで、work モードには明示的な workdir が必須です。

## v0.8.2 の新機能

- **`openrouter` vendor** — `curl` と `OPENROUTER_API_KEY` だけで
  OpenRouter API に直接ディスパッチ。どの omnilane インストールからでも
  数百のホスト型モデルに到達でき、コーディングエージェント CLI の追加は
  不要。advise/consult 専用(ファイル編集不可、work モードは明確に
  エラーで案内)、モデル slug は必須。例:
  `dispatch.sh --vendor openrouter --model anthropic/claude-sonnet-5 consult "..."`
- **`opencode` vendor** — マルチプロバイダ集約 CLI OpenCode 経由の
  ヘッドレスディスパッチ(`opencode run`)。advise モードは組み込みの
  読み取り専用 `plan` エージェントを使用し、work モードは `--auto`。
  デフォルトの `coding-overflow` チェーンの最終フォールバックに追加。

## v0.8.1 の新機能

- **Claude Code プラグインがルーティングリマインダーを自動読み込み** —
  プラグインに `SessionStart` フック(`hooks/hooks.json`)を同梱。
  セッション開始時(`startup|resume|clear`)にルーティングリマインダーを
  自動注入するため、`~/.claude/CLAUDE.md` を編集せずプラグインの
  インストールだけで有効になります。他の CLI は引き続き `install.sh` の
  指示ファイル方式です。

## v0.8.0 の新機能

- **2 つの新ディスパッチベンダー** — `kimi`(Moonshot Kimi Code CLI)と
  `qwen`(Alibaba Qwen Code CLI)が統一 runner 契約で加わりました:
  advise は読み取り専用、work は自動承認、API キー環境変数を除去して
  CLI 自身のサブスクリプションログインを使用、空出力は明示的な失敗。
  `--vendor kimi|qwen` で直接指名できます。
- **coding-overflow にフォールバックチェーン** — クォータ逃し弁が
  grok → kimi → qwen → `off` の順にフォールバックし、3 ベンダーの
  いずれか 1 つで動作します。runner はフェイクバイナリで契約テスト済み。
  実モデルでの報告を歓迎します。

## v0.7.1 の新機能

- **ルーティング表を更新(2026-07 モデルデータ)** — hardest-coding の第一候補を
  GPT-5.6 Sol **max** に変更。Artificial Analysis Coding Agent Index v1.1 で
  Sol (max) が 80 点の現行最高を記録し、旧「xhigh が max を上回る」スナップ
  ショットを置き換えました。
- **Claude バックアップを強化** — hardest-coding と hard-judgment の
  Claude Opus 4.8 バックアップを **xhigh** に変更。難しいタスクと長時間作業には
  extra effort を推奨する Anthropic 公式ガイダンスに従います。

## v0.7.0 の新機能

- **ディスパッチを事前にプレビュー** — `--dry-run` は解決済みの実行計画
  (vendor、モデル、モード、タイムアウト、副作用判定)を表示し、モデル呼び出しも
  ジョブ状態の作成も行いません。
- **バージョン付き JSON で自動化** — `--list`/`--explain`/`--validate` と
  `jobs list|status|result|stats` に `--json` エンベロープを追加。読み取り専用の
  `jobs wait`、`jobs audit`、決定的マニフェスト付きのオフライン
  `omnilane release-audit` も利用できます。
- **ローカルジョブを一気通貫で操作** — `jobs tail` で出力を覗き、`jobs retry` で
  完了ジョブを fail-closed に再実行、`prune --older-than` で古いジョブを整理。
  `--help` が全コマンドを網羅します。
- **インストールと補完を安全に** — `install.sh --check`/`--dry-run` は書き込みなしで
  ドリフトを報告し、`omnilane completion bash|zsh` が安全なタブ補完を提供。
  macOS 標準 Bash 3.2 のクラッシュを 5 件修正しました。

## v0.6.0 の新機能

- **ルーティングをオフラインで説明・検証** — `--explain` で各フォールバック
  候補を確認し、`--validate` で実効ルーティング表全体を検査できます。
  プロバイダー呼び出しやジョブ状態の作成は行いません。
- **ローカル状態を機械可読データで観測** — 有界な `jobs.sh stats` 集計と
  `omnilane doctor --json` により、タスクや結果本文を漏らさず自動化できます。
- **Live Board で二つのジョブを比較** — 読み込み済みジョブをメモリ内だけの
  参照スナップショットとして固定し、モデル経路と公開結果を並べて比較できます。
- **ロック回復時のノイズを削減** — 所有者ファイルが確認と読み取りの間に
  消えた場合も、誤解を招く欠落ファイル診断を出さず fail-closed を維持します。

## v0.5.1 の新機能

- **Git 管理外で Codex work を利用** — 通常のディレクトリを引き続きサポートし、
  Omnilane は `git init` を要求も自動実行もしません。
- **非 Git の停止を安全に処理** — 全体上限が未設定なら、解決済みの呼び出し単位
  ウォッチドッグを process group ヒューズとして使い、明示設定の優先順位と終了
  コードの意味は維持します。
- **表示バージョンを信頼可能に** — `VERSION` が `omnilane --version` と二つの
  plugin manifest を統一し、CI が変更履歴と五言語 README の一致を検査します。

</details>

## リファレンス

## オーバーレイの検証と再試行の詳細

評価表だけの更新では、呼び出し引数と実行ファイルの識別情報が同じ行の検証証拠を自動的に再利用します。点数・日付の変更は新しい上限に直ちに反映され、`omnilane resign`、GUI ログイン、通信、オーバーレイの書き換えは不要です。追加・変更された契約や実行ファイルだけ `omnilane resign --vendor VENDOR` で検証してください。拒否メッセージに対象行と GUI ターミナルの要否が表示されます。信頼済みスナップショットが同梱されていれば旧形式 1 もそのまま使えます。不明な古い出典は `omnilane resign --check` で確認してください。初期設定には `omnilane resign --init` を使用します。署名者承認の規則は変更しません。毎日の処理は `omnilane resign --daily`（または `bash scripts/resign-daily.sh`）を使います。失敗は非ゼロ終了となり、Telegram がなくても `omnilane doctor` がローカルの非公開記録を表示します。スケジューラーの自動インストールはありません。

API エラー、タイムアウト、未ログイン、利用枠、接続障害の行は `omnilane resign --vendor VENDOR` で再検証できます。非対話実行では各行の失敗から 20 時間待機します。対話実行、または `omnilane resign --retry-failed --vendor VENDOR` は直ちに再試行します。この指定で署名者の承認は省略されません。失敗証拠と時刻フィールドの有無を摘要で保護し、変更・削除された記録は報告して再試行を拒否します。

期限切れの証拠は未検証行と同じ経路で更新し、正常な行は再検証しません。実測モデル／強度の不一致は確定した結果なので、`--retry-failed` でも自動再試行しません。`omnilane doctor` で元の要求と CLI／供給側のモデル対応を調べ、原因を修正してから再検証を手配してください。以下の版別記録は当時の動作を説明しています。現行版では本節に従ってください。

## 🤖 AI アシスタントに omnilane を運転させる

アシスタント（Claude Code、Codex、Grok Build、Antigravity）はスキルファイルを読み、レーンの選び方とディスパッチの方法を学びます。マシンごとに一度、4 ステップです。

### ステップ 1：アシスタントにスキルを渡す

`./install.sh` は見つけた CLI すべてにリンクを張ります。手動の場合:

| アシスタント | 方法 |
|---|---|
| Claude Code | `claude plugin marketplace add <このリポジトリ>` の後に `claude plugin install omnilane@omnilane`（`/route`、`/route-jobs`、完了インボックスも付属）。または `skills/omnilane` を `~/.claude/skills/` にリンク |
| Codex | `skills/omnilane` を `~/.codex/skills/` にリンク |
| Grok Build | `grok plugin install <このリポジトリ> --trust` |
| Antigravity | [独立したプラグインをビルドし、厳格な検証後にインストール](docs/antigravity-plugin.md) |

### ステップ 2：「各 CLI が指定したモデルを本当に選ぶ」ことを一度だけ証明する

モデルが呼び出し元の場合、ディスパッチできるのはこのマシンが**証明済み**のターゲットだけです。たとえば `codex -m gpt-6.1-sol` が本当に Sol を動かしている、ということです。この証明はローカルファイルで、**トランスポートオーバーレイ（transport overlay）** と呼びます。パッケージには同梱されません。これが無いと、すべてのレーンがモデルの呼び出し元を `runtime-mapping-unverified` で拒否し、`omnilane doctor` は `no overlay configured` と警告します。

通常のデスクトップターミナルで作成してください。（ssh ログインのセッションは、CLI がログインに使うキーチェーンを読めないため、すべてを未ログインと報告します。）

```bash
omnilane resign --init
```

初回インストールは対話型ターミナルで実行します。既存のオーバーレイや `--daily` との併用は拒否されます。プローブと実際のディスパッチを検証し、初回信頼の署名者を記録した後、`local.sh` をバックアップして既存の設定を保ったままパスを登録します。安全でない署名や署名者の変更は許可しません。[手動の代替手順](docs/transport-overlay.md#first-installation)。

ログインしていないベンダーは `unprobeable` と報告され、未検証のままになるだけです。他のベンダーは動作します。

### ステップ 3：証明を手作業なしで最新に保つ

オーバーレイは各 CLI の実行ファイルをハッシュで固定します。そして **CLI は自分で更新されます**。週に一度ということも珍しくありません。更新後、そのベンダーのレーンはオーバーレイが再署名されるまで拒否されます。まず `omnilane resign --check --json` を実行し、次回実行で各ベンダーに対して何件のプロバイダーリクエストが予定されているか確認してください。実行ファイルが変わった場合はベンダー単位の走査が必要です。承認済みレジストリ更新では、改訂されたスコア説明に対するローカル再確認結果を含め、有効な証明を引き継げます。新しいリクエストや effort には個別のプローブが必要です。`omnilane resign` は公開前にステージング済みオーバーレイに対して実ディスパッチを確認します。移行が中断された場合、条件を満たす合格証明は最大 20 時間再利用できます。[リクエスト回数と再試行ルール](docs/transport-overlay.md#request-budget-and-resumption)

`--init` は初回信頼の署名者も記録します。古いオーバーレイに限り、人間のオペレーターが別途 `omnilane resign --record-signers` を実行してください。既存のチーム記録は Developer ID チャネルになりますが、現在のファイルは Apple の証明書チェーン、チーム、識別名、解決済みインストール場所を満たす必要があります。操作者の信頼設定がない既存の adhoc 記録には、更新によって信頼が追加されません。

```bash
omnilane resign --record-signers # 古いオーバーレイのみ、人間が実行
```

自分でパッチして adhoc 署名する場合は `omnilane resign --trust-adhoc claude` を使います。さらに**各ホストで個別に**正規の署名サンプルを確認し、`omnilane resign --trust-origin claude` を実行します。現在のサンプルが adhoc なら `omnilane resign --trust-origin claude --team TEAMID` を使い、独立して確認した 10 文字のチーム ID を指定します。端末と画面に示された明示的な確認入力が必須です。確認を省くフラグも既定のチームもありません。正規版と後続の adhoc 版はそれぞれ再検証されます。同じ場所の信頼は作成者の証明ではありません。adhoc サンプルには正規の識別子がないため、`--team` はその場所にあるチーム全体を承認します。置き換えるまでは、このチームが署名してそこに置いたどのプログラムも、この CLI に限らず出所チェックを通過して再検証の対象になります。`omnilane resign --check` と `omnilane doctor` には `"identifier_family": ""` と表示されます。製品に結び付けるには、正規の署名サンプルをインストールした状態で、`--team` なしで `omnilane resign --trust-origin claude` をもう一度実行します。チーム単位の承認が置き換えられます。

```bash
omnilane resign --trust-adhoc claude   # 自分で claude を adhoc 署名している場合のみ
```

固定済みのスクリプトや macOS 以外のネイティブ実行ファイルには `omnilane resign --trust-location VENDOR` を使います。場所の変更や新しいスクリプトは確認後に `omnilane resign --approve VENDOR` で一度だけ許可し、検証後に新しい場所を信頼できます。この許可はチャネルを作りません。`omnilane resign --revoke-origin VENDOR KIND` で取り消せます。`KIND` は `developer-id`、`adhoc`、`script`、`no-platform-signature`、または全位置チャネルを表す `location` です。空の取り消しリストも古い信頼設定より優先されます。

`omnilane resign --check` と `omnilane doctor` は種別とチャネル、拒否時は観測したチームと識別名を表示します。壊れた署名、検証不能、未署名の macOS ネイティブファイル、壊れた別ホストの設定は必ず停止し、承認では修復できません。出所とログインの問題は別の案内になります。有効なインストールや当該ホストのバックアップを復元してから再試行してください。 出所による停止は実行ファイルが変更された場合に適用されます。固定済みで未変更の実行ファイルは、未検証行の補完、再試行、証拠更新の既存ルールを維持します。

チャネルはホスト固有の `$OMNILANE_HOME/transport-origins.local.json` に 0600、原子的更新、変更前バックアップ付きで保存されます。ホスト間でコピーしないでください。`resign --init` は現在、記録済みの識別情報・パス・ポリシー項目がないベンダーごとに、ステージングしたポリシーで初回の信頼登録を呼び出します。適格な実行ファイルの出所を確認し、ローカルの adhoc 署名を拒否して、設定と検証が成功した場合にのみ信頼を保存します。既存の信頼を上書きせず、アップグレードによってスクリプトや非 macOS バイナリを自動で信頼することもありません。アシスタントは信頼、承認、署名者記録、取り消しのコマンドを自分で実行してはいけません。

あとは毎日実行させます。スケジューラーは何でも構いませんが、必ず**デスクトップのログインセッション内**で動かしてください（CLI にはキーチェーンが必要です）。macOS なら LaunchAgent が使えます。

```bash
cat > ~/Library/LaunchAgents/dev.omnilane.resign.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>dev.omnilane.resign</string>
  <key>ProgramArguments</key><array><string>/bin/zsh</string><string>-lc</string><string>omnilane resign --daily</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>9</integer><key>Minute</key><integer>0</integer></dict>
  <key>StandardOutPath</key><string>/tmp/omnilane-resign.log</string>
  <key>StandardErrorPath</key><string>/tmp/omnilane-resign.log</string>
</dict></plist>
EOF
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/dev.omnilane.resign.plist
```

上の LaunchAgent は任意の設定例で、自動インストールされるスケジューラーではありません。自分のデスクトップログイン環境で `launchctl kickstart gui/$(id -u)/dev.omnilane.resign` を実行し、`omnilane doctor` で結果を確認してください。

`omnilane resign` の終了コード:

| 終了コード | 意味 | あなたがすること |
|---|---|---|
| 0 | 変更なし、または変更されたものはすべて再署名済み | 何もしない |
| 10 | `--check` のみ: 何かが変わった | `omnilane resign` を実行 |
| 20 | 出所、ログイン、または検証に対応が必要 | 個別の案内に従う。承認で壊れた署名、未署名、検証不能を回避できない |
| 30 | 候補の検証またはディスパッチが失敗した、または検証中に本番ファイルが変更された | レポートと同時変更の有無を確認してから再試行する |
| 2 | オーバーレイが未設定 | ステップ 2 を行う |
| 40 (`EXIT_HOST_CONFIG`) | ホスト設定の読み込み失敗、または設定済みオーバーレイが読めない・JSON が不正。変更なし | stderr のパスと原因を修正。定期ジョブの通知方針は管理者が決める |
| 50 (`EXIT_BUSY`) | このホストで別の `omnilane resign` が実行中。読み書きなし | それが終わってから実行する |
| 60 | 検証済みセレクターは反映済み。保持された残りのセレクターは再検証待ち | `omnilane doctor` で原因を確認し、解消後に `omnilane resign` を実行 |

引数の使い方エラーも終了コード 2 です。設定済みだが読めないオーバーレイは 2 ではなく 40 です。

### ステップ 4：アシスタントの中から試す

アシスタントに `omnilane whoami` を実行させてください。自分がどのモデル・どの effort で動いているかと、スコアが返るはずです。続けて小さな仕事を委任させます。「omnilane で triage レーンに、このリポジトリの TODO コメントの数を数えさせて」。

拒否された場合、どの確認で失敗したのか、何をすべきかが拒否メッセージに書かれています。

| `failed_gate` | 平たく言うと | 直し方 |
|---|---|---|
| `caller-identity` | どのモデルが依頼しているのか omnilane に分からない | `omnilane whoami` をそのツール呼び出しの**唯一のコマンド**として実行させる。特に Codex は `; echo $?`、`&&`、パイプの後ろでは読み取れない |
| `target-transport` | このマシンがそのターゲットを証明していない、またはその後 CLI が更新された（承認済みの更新は `omnilane resign` でリクエスト 0 件の再固定が可能）、あるいはディスパッチが別モデルで応答した（`dispatch-model-mismatch`） | `omnilane resign`（ステップ 3）。モデル不一致の場合は該当行を再プローブ |
| `downward-ceiling` | ターゲットのモデルのスコアが依頼側より高い。モデルは横か下にしか委任できない | 拒否メッセージの `eligible_lanes` から選ぶか、より高い effort でアシスタントを起動する |

既存のスレッドを起こす Codex のオートメーションは effort を記録しません。omnilane はその呼び出し元を拒否する代わりに、そのモデルの最低スコアに制限します。安いレーンはそのまま動き、高いレーンはどの effort なら届くかを教えます。

完了通知と `$OMNILANE_HOME/inbox/` のセッション紐付け・配信の詳細は[職長（Foreman）完了インボックス](#職長foreman完了インボックス)を参照してください（スキルのリンクだけではプラグインの通知機能は入りません）。

## 🧭 仕組み

omnilane は、**どの** agentic CLI のメインループでも、サブタスクをレーンに
分類し、各レーンをその作業が最も得意なベンダーへヘッドレスで
ディスパッチさせる仕組みです。既存のサブスクリプションログインをそのまま
使います(`openrouter` vendor は例外:CLI 不要、API キー一つで直接接続):

```mermaid
flowchart LR
    M["メインループ<br/><i>任意の CLI</i>"] --> T{{"routing.yaml<br/>一枚の共有テーブル"}}
    T -->|hardest-coding| C1["Gemini — 4 Carbon (High)<br/><i>または Claude — Opus 5.5 (high)</i>"]
    T -->|bulk-mechanical| C2["Codex — GPT-6.1 Sol"]
    T -->|taste-final| C3["Claude — Sonnet 5.5"]
    T -->|long-context| C4["Codex — GPT-6 Astra"]
    T -->|live-search| C5["Grok — 4.7"]
    T -->|"arbitrate(オプトイン)"| C6["vote — 1-4 モデルパネル"]
```

- **`routing.yaml`** — レーン → ベンダー+モデル+推論エフォート。
  一つのファイルを四つのハーネスが共有します。
- **フォールバックチェーン** — レーンには複数の候補を並べられます
  (`codex … | claude … | off`)。実際にインストールされている最初のベンダー
  CLI が選ばれるため、一〜二社の契約でも同じテーブルが機能します。
- **`scripts/dispatch.sh [--vendor V] <レーン> "<タスク>"`** — テーブルを
  解決し、該当ベンダーの CLI をヘッドレスで起動します。`--vendor` は
  指定ベンダーに固定し、フォールバックしません。
- **`skills/omnilane/SKILL.md`** — 四つのハーネス共通のスキル:
  自分のモデルを特定し、自分のレーンは自前で実行、残りはディスパッチ。
- **`omnilane mcp`** — 同じルーティングを MCP stdio サーバーとして提供。
  スキルではなく MCP で統合するホスト向け。

<div align="center">

| | | |
|:---:|:---:|:---:|
| 🧭 **一枚のテーブル**<br/>四つのハーネスで共有 | 🪂 **フォールバックチェーン**<br/>手持ちの CLI へ自動降格 | 🗳️ **オピニオンパネル**<br/>重大な判断はマルチモデル投票 |
| 🔒 **安全機構**<br/>ロック · ウォッチドッグ · ネスト禁止 | 🌏 **五言語対応**<br/>インストーラーが母語で対話 | ↩️ **完全可逆**<br/>`--uninstall` で全て元通り |

</div>

## 🛤️ レーン一覧(デフォルト。実効値は `scripts/dispatch.sh --list` で確認)

AA `aa-v5.0.1-2026-11-13-v2`：**承認済み（2026-11-14 に操作者が承認）**。実測済み構成 75 件と明示指定専用の派生上限 23 件を含みます。以下はこのスナップショットにおける 0.63.0 当時の再順位付けです：6 つの価値レーン（`hardest-coding`、`bulk-mechanical`、`hard-judgment`、`taste-final`、`ui-draft`、`long-context`）は先頭に `scripts/aa_rebaseline.py value` のチェーン全体を置き、残りの採点済み候補を従来の相対順で後ろに続けます（`bulk-mechanical` の第一候補は GPT-6.1 Sol medium から GPT-6.1 Sol xhigh に変更、`hardest-coding` と `ui-draft` では Carbon の直後に Claude Opus 5.5 high が入ります）。`coding-overflow` は未採点の Kimi／Qwen／OpenCode 行を外し、`fast-agentic` は AA v5.0.1 で初回トークン遅延が未公表のため従来の順序を維持します。`gemini-pro-orchestrator-g1-pro`（代理上限 54）と 22 件の低強度上限行は明示指定専用で、どのレーンにも入らず呼び出し元の上限を根拠付けられず、人間オペレーター免除の下でも `omnilane resign` によるホスト証明が必要です。[再ベースライン報告](docs/reports/aa-rebaseline-2026-11-13-v2.md) · [Orchestrator 設計](docs/reports/aa-orchestrator-2026-11-13.md) · [全レーン再順位報告](docs/reports/aa-lane-rerank-2026-11-13.md)。

AA `aa-v5.0.1-2026-11-13-v1` は2026-11-13に承認され、当時の採点済み構成は75件でした。2026-11-13当時の元スナップショットでは、Gemini 4 Hydrogen（xhigh 54、high 51、medium 41、low 27）が採点され、これを作成したホスト上のagy 1.5.7は4つのセレクターを一覧表示していました（`gemini-4-hydrogen-xhigh`を含む）。価値ルールは当時Hydrogenのどの行も選びませんでした。Hydrogen Highは当時、Argon Highを含む各レーンでその直後に置かれていました。その時点ではArgonが受けていた`--vendor gemini`呼び出しは引き続きArgonを選び、HydrogenはArgonを使えないホスト（Google AI Ultraのみ）に限って選択可能でした。これは2026-11-13の履歴のみです。`aa-v5.0.1-2026-11-19-v2`以降、Gemini 4 Hydrogen XHighとGemini 4 Neon XHighは比較専用で、派遣対象外です。過去のスコアは保持します。Carbonと同様に、Hydrogenは当時`omnilane resign`によるホスト証明がなければ派遣されず、証明のないホストではレーンがスキップしていました。

AA `aa-v5.0.1-2026-11-12-v1`：**approved（2026-11-12 に操作者が承認）**。同じ AA v5.0.1 の取得データを使い、採点済み構成は 71 件。Gemini 4 Carbon（high 60、medium 58、low 54。Antigravity の Google AI Ultra 向け、agy 1.5.5）を比較専用から採点対象に移し、`gemini-4-carbon-high`／`-medium`／`-low` で指定できます。これらのセレクター文字列は、強度をモデル ID に含める agy の慣例から推定したもので、Google は公表しておらず、まだどのホストでも実測されていません。Ultra（ADC）権限のあるホストで `omnilane resign` を実行して確認します。価値ルールにより Carbon high（次に low）が hardest-coding、Carbon medium が ui-draft の先頭になります。その他の順位は変わらず、`omnilane resign` で Carbon を証明していないホストはスキップして従来どおり選びます。[証拠](docs/reports/aa-rebaseline-2026-11-12.md)。

AA `aa-v5.0.1-2026-11-10-v1`：**approved（2026-11-10 に操作者が承認）**。AA Intelligence Index v5.0.1 に切り替え、採点済み構成は 68 件。Claude Fable 5.2（max 65、xhigh 62、high 62、medium 56、low 54。Claude Code 2.1.321 以降が必要）を追加し、v5.0.1 で採点されなくなった構成を外しました。このスナップショット時点では Fable 5.2 xhigh が hardest-coding と hard-judgment の第一候補になり、Claude Opus 5 がスコアを失ったため long-context は GPT-6 Astra (medium) が先頭でした。Gemini 4 Carbon は当時リファレンス行でディスパッチ可能な ID がなく、どのレーンにも入っていませんでした。各ホストで一度 `omnilane resign` を実行し、新しい表に対して overlay を再検証する必要があります。[証拠](docs/reports/aa-rebaseline-2026-11-10.md)。`aa-v4.3.2-2026-10-28-v1`（2026-10-28 承認）を置き換えます。

AA `aa-v4.3.2-2026-10-27-v1`：**approved（2026-10-27、新モデルを取り込むという同日の操作者の指示に基づきコントローラーが承認）**。130 件の採点済み構成と 9 件の未評価構成。GPT-6.1 Terra（6 構成、max 48）を追加し、価値ルールが選ぶ位置で hardest-coding・bulk-mechanical・ui-draft・fast-agentic に入れました。各レーンの第一候補は変わりません。ホストのトランスポート検証は引き続き必要です。[証拠](docs/reports/aa-rebaseline-2026-10-27.md)。`aa-v4.3.2-2026-10-18-v1`（2026-10-19 承認）を置き換えます。

AA `aa-v4.3.2-2026-10-08-v1`：**approved（2026-10-08 に操作者が承認済み）**。Haiku 5.5 の `claude-haiku-5-5` ID と五段階の effort は 2026-10-08 に公式確認済み。ホストのトランスポート検証は引き続き必要です。[証拠](docs/reports/aa-haiku-5-5-evidence-2026-10-08.md)。

AA スナップショット `aa-v5.0.2-2026-12-01-v1` は承認済み（`approved`）です。Neon を使うにはホストごとに通信の検証が必要です。Hydrogen XHigh と Neon XHigh は比較専用で、派遣対象外です。過去のスコアは保持します。`gemini-pro-orchestrator-neon` はメニューに表示されますが、モデルからの委任に使える AA スコアはありません。 丸め後のスコアが9件変わりました。93の呼び出し元と11のレーンの組み合わせのうち、21件で最初に選ぶモデルが変わり、3件でスコア上限内の候補がなくなりました。 [スコアとレーンの差分](docs/reports/aa-rebaseline-2026-12-01.md) · [Mythos 5.2 のスコア出典](docs/reports/claude-mythos-5-2-scores.md)
表は上の過去のスナップショットではなく、0.63.5 の [routing.yaml](routing.yaml) に同梱されたチェーンを示します。

| レーン | 第一候補 | バックアップ | 用途 |
|---|---|---|---|
| 🔥 hardest-coding | GPT-6.2 Astra (xhigh) | Gemini 4 Carbon (High) → Gemini 4 Carbon (Low) → Claude Opus 5.5 (high) → Claude Sonnet 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Fable 5.1 (high) → GPT-6.2 Astra (low) → GPT-6.1 Terra (xhigh) → Claude Sonnet 5.5 (high) → Claude Fable 5.1 (low) → Claude Fable 5.2 (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → GPT-6.2 Sol (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (medium) → GPT-6 Astra (xhigh) → Claude Opus 5.5 (xhigh) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (low) → Claude Opus 5.5 (low) → GPT-6.1 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6.1 Terra (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 4 Argon (Medium) → Gemini 3.8 Flash (Medium) → Grok 4.7 (high) → Grok 4.7 (low) | 最難関の実装、深い根本原因調査、正確性が重要な修正 |
| 🏗️ bulk-mechanical | GPT-6.2 Sol (medium) | GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → GPT-6.2 Astra (low) → GPT-6.2 Sol (low) → GPT-6.1 Terra (medium) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (high) → GPT-6.1 Sol (low) → Claude Sonnet 5.5 (medium) → Claude Haiku 5.5 (low) → GPT-6.1 Terra (low) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | リファクタリング、移行、テスト、大規模レビュー——機械的な持久作業 |
| 🧹 triage | GPT-6 Luna (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 | 大量スキャン、一次選別 |
| ⚖️ hard-judgment | Claude Fable 5.2 (xhigh) | Claude Fable 5.2 (medium) → Claude Fable 5.2 (low) → Claude Fable 5.1 (xhigh) → Claude Opus 5.5 (medium) → Claude Fable 5.1 (high) → Claude Fable 5.1 (medium) → Claude Fable 5.1 (low) → GPT-6.2 Astra (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.1 Sol (xhigh) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → GPT-6.2 Sol (medium) → GPT-6.1 Sol (medium) → GPT-6.2 Astra (low) → GPT-6 Astra (low) → Claude Opus 5.5 (low) → GPT-6.2 Sol (low) → GPT-6.1 Sol (low) → Gemini 3.8 Flash (High) → Claude Sonnet 5.5 (medium) → Gemini 3.8 Flash (Medium) → Claude Haiku 5.5 (high) → Claude Sonnet 5.5 (low) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Grok 4.7 (high) → Grok 4.7 (low) | アーキテクチャ判断、深い推論、セカンドオピニオン |
| ✒️ taste-final | Claude Sonnet 5.5 (xhigh) | Claude Sonnet 5.5 (high) → Grok 4.7 (high) → GPT-6.2 Astra (xhigh) → GPT-6.2 Sol (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Sol (high) → GPT-6.2 Sol (medium) → GPT-6 Astra (xhigh) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (high) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (xhigh) → GPT-6.2 Sol (low) → Claude Haiku 5.5 (xhigh) → Grok 4.7 (low) → Claude Haiku 5.5 (high) → Claude Haiku 5.5 (medium) → GPT-6 Luna (xhigh) → GPT-6 Luna (high) → GPT-6 Luna (medium) → GPT-6 Luna (low) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) | ユーザー向け文章、プロンプト／文書の仕上げ、文体判断 |
| 💬 consult | GPT-6.2 Astra (xhigh) | GPT-6.2 Astra (high) → GPT-6 Astra (xhigh) → Claude Opus 5.5 (xhigh) → Grok 4.7 (high) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) | 指名モデルへの直接相談。フォールバック防止のため `--vendor` を維持 |
| 🎨 ui-draft | Gemini 4 Carbon (Medium) | Gemini 4 Argon (Medium) → Claude Opus 5.5 (high) → GPT-6.1 Sol (high) → GPT-6.1 Sol (xhigh) → GPT-6.1 Sol (medium) → GPT-6.1 Terra (high) → Claude Opus 5.5 (low) → GPT-6.2 Astra (xhigh) → GPT-6.2 Astra (high) → GPT-6.2 Astra (medium) → Claude Opus 5.5 (medium) → GPT-6.2 Astra (low) → GPT-6.1 Terra (medium) → GPT-6.1 Sol (low) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → GPT-6.1 Terra (low) → GPT-6 Luna (xhigh) → GPT-6 Luna (low) → Claude Haiku 4.5 → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | デザインシステム／参照画像がある場合だけの UI ドラフト |
| 📚 long-context | GPT-6.2 Astra (xhigh) | GPT-6 Astra (medium) → GPT-6.2 Sol (low) → GPT-6.1 Sol (low) → GPT-6 Luna (high) → GPT-6 Luna (low) → GPT-6.2 Astra (high) → GPT-6.2 Sol (xhigh) → GPT-6.2 Sol (high) → GPT-6.2 Astra (medium) → GPT-6.1 Sol (medium) → GPT-6.2 Sol (medium) → GPT-6.2 Astra (low) → GPT-6 Astra (low) → Claude Opus 5.5 (xhigh) → Claude Opus 5.5 (medium) → Claude Sonnet 5.5 (low) → Claude Haiku 5.5 (medium) → Claude Haiku 5.5 (low) → Claude Haiku 4.5 → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Grok 4.7 (low) | 長文書の抽出と統合。AA-LCR、コスト、スループット順 |
| ⚡ fast-agentic | GPT-6.1 Sol (medium) | GPT-6.1 Terra (medium) → GPT-6.1 Terra (low) → GPT-6 Astra (medium) → GPT-6.1 Sol (low) → GPT-6 Astra (low) → GPT-6.2 Sol (medium) → GPT-6.2 Sol (low) → GPT-6.2 Astra (medium) → GPT-6.2 Astra (low) → Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (Medium) → Claude Sonnet 5.5 (medium) → Claude Opus 5.5 (low) | 高速なマルチステップ agentic ループ、マルチモーダル確認 |
| 📡 live-search | Grok 4.7 (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → Claude Opus 5.5 (low) → off | リアルタイム X／Web 検索とソーシャル文脈 |
| 🚰 coding-overflow | Grok 4.7 (high) | Gemini 4 Argon (High) → Gemini 4 Hydrogen (High) → Gemini 4 Neon (High) → Gemini 3.8 Flash (High) → off | Codex クォータ不足時の中級コーディング逃がし弁 |
| 🗳️ arbitrate | off (opt-in vote panel) | — | 重大判断用の内蔵意見パネル。デフォルト無効、`routing.local.yaml` で有効化し、投票者・ラウンドごとに 1 コール |

有効な 11 レーンすべてで、Gemini の候補は Argon High → Hydrogen High → Neon High の順です。その後の候補はレーンごとに異なります。Argon Medium は実測値 48 で `ui-draft` と `hardest-coding` に含まれます。Argon Low は明示指定専用の上限 48 で、レーンには入りません。Gemini はホストのトランスポート検証が必要です。`consult --vendor gemini` は他ベンダーに切り替わらず、未検証または上限を超える候補を飛ばすことがあります。

表のフォールバック欄は設定された候補であり、ホストで選ばれた結果ではありません。`omnilane list` は各レーンについて利用可能性に基づく結果を 1 件表示し、`omnilane route --explain LANE` は候補を順に表示します。呼び出し元、モード、トランスポートの条件は、ベンダーを呼び出さない `omnilane route --dry-run [flags] LANE "TASK"` で確認します。

> **0.63.0 全レーン価値再順位（`aa-v5.0.1-2026-11-13-v2`）：** Gemini 4 Carbon (High) が `hardest-coding` の先頭（Carbon 未証明ホストでは Claude Opus 5.5 (high) が第一候補）、Claude Fable 5.2 (xhigh) が `hard-judgment` の先頭、GPT-6.1 Sol (xhigh) が `bulk-mechanical` の先頭、Gemini 4 Carbon (Medium) が `ui-draft` の先頭です。変更前後のチェーンとスコアは[全レーン再順位報告](docs/reports/aa-lane-rerank-2026-11-13.md)と [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md) を参照してください。レーンごとのトレードオフは [FAQ](#-faq) にあります。

### 自然言語コンサルテーション

`omnilane` スキルまたは `/route` では、普通に
**「Opus にこのアーキテクチャを厳しく検討してもらって。」** と頼めます。
自然言語を解釈するのは Agent Skill であり、`dispatch.sh` に自由文の shell
パーサーを追加するものではありません。

- 能力だけを尋ねる質問には、該当レーンで現在最初に利用可能なモデルを回答し、
  モデル呼び出しは行いません。
- 一般的なベンダー名は、そのベンダー用に `consult` で設定された候補を使います。
- Opus などの標準モデル別名はスキル表の正確なモデルファミリーに固定します。
  明示した対象が存在しない、または CLI が使えない場合は明確に失敗し、別の
  ベンダーやモデルファミリーへフォールバックしません。

<details>
<summary><b>モデルの役割ガイド（それでも委任は必要）</b></summary>

<br/>

レーンに最適なモデルは、誰がコントローラーかによって変わりません。以下は役割の
目安であり、自分で実行してよいという例外ではありません。同じモデルでも委任します。
ネイティブエージェントを使えるのは、呼び出し側がモデル、effort、モード、作業
ディレクトリ、ツール、分離方式、ライフサイクルがすべて一致すると明示した場合だけで、
それ以外は CLI を使います。コントローラーは編成と検証を担い、ワーカーは再委任しません。
以下は 0.63.0 当時の例です。現在の既定値は上のレーン表、呼び出し元の上限は[スキル](skills/omnilane/SKILL.md#notes-for-your-main-model)を参照してください。

以下の開始位置は AA v5.0.1 の実測スコア上限だけから求めたものです（`aa-v5.0.1-2026-11-13-v2`、0.63.0 全レーン価値再順位。明示指定専用の派生上限は呼び出し元の上限に使えません）。
継承された上限、ホストでのプローブ失敗、クォータによって、チェーンがさらに下へ進む
ことがあります。

- **Claude Code · Fable 5.2**——上限が最も高いプロンプトレベルのコントローラー（Claude Code 2.1.321 以降が必要）。hard-judgment の先頭（xhigh、次いで medium、low）であり、hardest-coding では 10 個の価値枠の直後にある最初のフォールバック（11 番手、xhigh）です。max、xhigh、high（65／62／62）では hard-judgment が Fable 5.2 自身から始まり（それでもディスパッチします）、hardest-coding は Carbon 証明済みホストでは Carbon High から、未証明ホストでは Opus 5.5 high から始まります。medium（56）と low（54）では hardest-coding が Carbon Low（証明あり）または Opus 5.5 high（証明なし）から、hard-judgment がそれぞれ Fable 5.2 medium、Fable 5.2 low から始まります（low では consult が Grok 4.7 から始まります）。
- **Claude Code · Fable 5.1**——xhigh は hard-judgment の 4 番手（high、medium、low が Opus 5.5 medium の後ろで価値枠の前半を締めくくります）で、high と low は hardest-coding の価値枠（6 番手・10 番手）です。xhigh（50）では、hard-judgment は Fable 5.1 xhigh 自身から始まり（それでも委任します）、hardest-coding と taste-final は Sonnet 5.5 xhigh から、bulk-mechanical と ui-draft は GPT-6.1 Sol high から、fast-agentic と long-context は GPT-6.1 Sol medium から始まります。
- **Claude Code · Opus 5.5**——high は ui-draft の 2 番手（Carbon Medium の直後）、hardest-coding の 3 番手（Carbon High と Low の直後のため、Carbon 未証明ホストでの第一候補）です。medium は hardest-coding と hard-judgment の両方で 5 番手です。xhigh（57）では hardest-coding が Carbon Low（証明あり）または Opus 5.5 high（証明なし）から、bulk-mechanical が GPT-6.1 Sol xhigh から、hard-judgment が Fable 5.2 medium から、ui-draft が Opus 5.5 high から始まります。medium（48）では hardest-coding と hard-judgment が Opus 5.5 medium 自身から、bulk-mechanical、ui-draft、long-context が GPT-6.1 Sol medium から始まります。
- **Claude Code · Opus 5**——実測スコアが残っているのは max（44。下位 effort は明示専用の上限 44 のみ）だけなので、明示的に指名する独立レビュー役であり、どのレーンにも入っていません。上限 44 では hardest-coding が Sonnet 5.5 high から、bulk-mechanical と ui-draft が GPT-6.1 Terra high から、hard-judgment が Fable 5.1 medium から、long-context が Astra low から始まります。
- **Codex · GPT-6.1 Sol**——bulk-mechanical の先頭（xhigh、次いで high、medium）と fast-agentic の先頭（medium）です。medium は hardest-coding の 7 番手、xhigh は hard-judgment の 9 番手、high／xhigh／medium は ui-draft の 3〜5 番手、medium／low は long-context の 2・4 番手です。xhigh（52）では hardest-coding と ui-draft が Opus 5.5 high から、bulk-mechanical が GPT-6.1 Sol xhigh 自身から、hard-judgment が Fable 5.1 xhigh から、long-context が Astra medium から始まります。high（50）では hardest-coding が Sonnet 5.5 xhigh から、bulk-mechanical と ui-draft が GPT-6.1 Sol high から始まります。
- **Codex · Astra**——consult（xhigh）と long-context（medium、low は 3 番手）の第一候補で、xhigh は hardest-coding（12 番手）と taste-final（4 番手）のフォールバック側に並びます。xhigh（55）では hardest-coding が Carbon Low（証明あり）または Opus 5.5 high（証明なし）から、bulk-mechanical が GPT-6.1 Sol xhigh から、hard-judgment が Fable 5.2 low から始まります。必要なら `--vendor codex --effort max` を明示的に指定してください。明示した model／effort が常に優先されます。
- **Codex · GPT-6.1 Terra**——Sol の下に続く Codex のコスパ枠です。fast-agentic の 2・3 番手（medium、low）、bulk-mechanical の 4・5 番手（high、medium）、hardest-coding の 8 番手（xhigh）、ui-draft の 6 番手（high）、taste-final の 8 番手（xhigh）。xhigh（45）では hardest-coding が Terra xhigh 自身から、bulk-mechanical と ui-draft が Terra high から、hard-judgment が Fable 5.1 medium から、long-context が Astra low から始まります。GPT-5.6 Terra は実測スコアが max（32）だけで、どのレーンにも入っていません。
- **Grok Build · Grok 4.7**——live-search と coding-overflow の第一候補、taste-final の 3 番手（high で価値枠入り、low はフォールバック 10 番手）、consult の 3 番手で、hardest-coding と hard-judgment では Grok のフォールバック末尾を担います（low は bulk-mechanical、ui-draft、long-context の末尾にも入ります）。high（上限 35）では hardest-coding が Opus 5.5 low から、bulk-mechanical が GPT-6.1 Sol low から、hard-judgment が Flash High から、taste-final が Grok 4.7 high 自身から始まります。Grok 4.6 はどのレーンにも入っていません。API シグネチャと引用した事実は必ず検証してください。
- **Antigravity · Gemini 4 Carbon／Argon／Hydrogen／3.8 Flash**——Carbon は Google AI Ultra ホストで証明済みなら hardest-coding（High 60、Low 54）と ui-draft（Medium 58）の先頭に立ち、未証明ホストではスキップされます。Argon High（50）とその直後の Hydrogen High（51）が arbitrate を除くすべてのレーンで Gemini の枠を占め、Flash より前に並びます。Flash はその後ろのベンダー横断フォールバックで、consult、ui-draft、hard-judgment、live-search、coding-overflow では High、hardest-coding、bulk-mechanical、taste-final、long-context、fast-agentic では Medium、triage では Low を使います。エージェント／コーディングのベンチマークから、見た目のセンスやコントローラーとしての適性を推し量らないでください。

</details>

## アシスタント自身のサブエージェントを使う

omnilane は既定でベンダーのコマンドラインツールに仕事を渡します。仕事をすべきモデルがアシスタント**自身のベンダー**のものである場合、別の CLI を経由するのは回り道です。ログインがもう一つ、プロセスがもう一つ、その CLI が更新されれば壊れる箇所がもう一つ増えます。多くのアシスタントは自分でサブエージェントを起動でき、omnilane はそのための計画を立てられます。方法は二つです。

**アシスタントとまったく同じものを動かすワーカー（`--inherit`）。** アシスタントは*モデルも effort も指定せずに*サブエージェントを起動するので、ワーカーは呼び出し元の複製です。複製が本体より強くなることはなく、omnilane のスコア確認が防ごうとしているのはそれだけです。したがってこの経路にはベンダー CLI もトランスポートオーバーレイも不要で、呼び出し元の effort が不明でも、オーバーレイが古くなっていても動きます。

```sh
omnilane native-context --workdir /absolute/repo --inherits-caller-runtime   # prints a capability file
omnilane route --inherit --native-context /path/printed/above --workdir /absolute/repo triage "Count the TODO comments"
# -> a PENDING handoff (JSON). The assistant now starts its own sub-agent with no
#    model argument, checks the result, and records it:
omnilane jobs --json complete-native JOB_ID /absolute/completion.json
omnilane jobs --json status JOB_ID
```

正直な部分: ハンドオフには `satisfies_lane_target: false` と記されます。ここでのレーンは仕事の種類を示すラベルにすぎません。この方法で得た結果は「アシスタント自身のサブエージェント」によるものであり、「hardest-coding のモデル」によるものでは決してありません。呼び出し元より強いモデルを必要とするレーンは、引き続き拒否されます。`--inherits-caller-runtime` は「自分のサブエージェントツールはそう動く」というアシスタント自身の申告であり、omnilane からは観測できません。アシスタントごとに分かっていること:

| アシスタント | モデル引数なしのサブエージェント |
|---|---|
| Claude Code | メイン会話のモデルを使い、effort はセッションのものを引き継ぐと公式ドキュメントに明記（エージェント定義が指定する場合を除く）。組み込みの general-purpose エージェントで `CLAUDE_CODE_SUBAGENT_MODEL` が未設定のとき成立。自分のホストで継承動作を確認してください |
| Codex | モデルも effort も付けない `collaboration.spawn_agent`。自分のホストで継承動作を確認してください |
| Grok Build | 親のモデルを引き継ぐとドキュメントに明記（同梱の `general-purpose` は `model: inherit`）。effort については記載なし。自分のホストで対応状況を確認してください |
| Antigravity | `agy` 1.2.7 にサブエージェントツールが見当たらない。利用不可 |

**アシスタントのツールが選択できる特定のモデル。** ツールが実際に受け付けるものを capability ファイルに記述し（`omnilane native-context` の出力から始め、正確なモデルと effort の組ごとに行を追加）、通常の `omnilane route` に `--native-context FILE` を渡します。omnilane がサブエージェントを使うのは、ある行が完全に一致したときだけです。モデル、effort、モード、workdir、ツール、分離方式、ライフサイクルのすべてです。同じベンダーは同じモデルではなく、インストール済みの CLI から推測することもありません。`--executor native` はフォールバックせず失敗し、`--executor cli` は外部 CLI を強制します。ファイルが無いというだけで同一ベンダーのターゲットが CLI を経由した場合、ディスパッチはそれを明示するようになりました。

どちらの場合も、サブエージェントはアシスタントのツールとファイルシステムを共有します。OS レベルのサンドボックスは無く、`advise`／`work` は意図であって強制ではありません。バックグラウンド、常駐、名前付きスレッド、複数ラウンド、投票、`sysops` は CLI 経路のままです。プロトコル処理には Python 3.9 以上が必要です。スキーマ、完了ファイル、エージェントの再利用とキャンセル: [docs/native-executor.md](docs/native-executor.md)。

## 🖥️ Live Board

すべてのディスパッチは——フォアグラウンドでも `--background` でも——ディスク上の
ジョブとして記録されます。Live Board はそのジョブストアの上に載る、任意かつ
読み取り専用のローカルワークベンチです:各モデルに何を頼み、何が返り、どう
ルーティングされ、まだ実行中かを一目で確認できます。

<div align="center">

<img src="docs/live-board.png" alt="Omnilane Live Board デスクトップ表示——左にジョブ一覧、右に選択中ジョブのタスク・公開結果・モデルパス" width="820"/>

<img src="docs/live-board-mobile.png" alt="Omnilane Live Board モバイル表示——検索可能なジョブ一覧とステータスフィルター" width="280"/>

</div>

```bash
omnilane ui start    # サーバーを起動または再利用し、認証済み URL を表示
omnilane ui status   # ローカルサーバーの状態を確認
omnilane ui url      # 現在の認証済み URL を表示
omnilane ui stop     # 正常に停止
```

デスクトップではジョブ一覧と詳細ペインを別々にスクロールでき、モバイルでは
一覧／詳細の切り替えと戻る操作、Esc に対応します。Server-Sent Events(SSE)は
フォーカス中の行を作り直さず更新し、短い切断では最後のスナップショットを保持して
再接続します。読み込み済みジョブを参照として固定し、別のジョブを選ぶと、モデル
経路と公開結果を横並びで比較できます。参照スナップショットはブラウザのメモリ内
だけに保持され、ページを閉じると消えます。`127.0.0.1` のみにバインドし、
ランダムトークンで保護された読み取り専用画面です。`task.txt` と公開用 `out.txt`
のみを表示し、ワーカーや
ベンダーの生ログは表示しません。

画面は英語・日本語・韓国語・繁体字中国語・簡体字中国語で読めます。初回はブラウザ
の言語に従い、ヘッダーの切り替えで上書きでき、選んだ言語はローカルに記憶されます。

Live Board、呼び出し元の識別、トランスポートの再署名には Python 3.9 以降が必要です。通常のセットアップとディスパッチに Bash ラッパーだけでは足りません。

### 職長（Foreman）完了インボックス

完了したディスパッチは `$OMNILANE_HOME/inbox/` に非公開の完了記録を書き込みます。Claude Code の `SessionStart` フックが各職長のフック提供のセッション ID を稼働中のプロセスツリーに結び付け、同梱の `UserPromptSubmit` フックが職長の次のプロンプト時にそのセッション所有の記録を最大 10 件まとめて原子的に配信します。セッション ID のない古い記録は引き続き元のディスパッチの `workdir` スコープを使い、取得済みの記録は `inbox/consumed/` へ移動します。記録作成を無効にするにはディスパッチ時に `OMNILANE_INBOX=0` を設定します（既定は有効）。

## 📦 インストール

前提:ルーティングしたいベンダー CLI(`codex`、`claude`、`grok`、`agy`、
任意で `kimi`、`qwen`、`opencode`)がログイン済みで `PATH` 上にあること——
**持っている分だけで OK**、足りないレーンは自動的に降格します。
`openrouter` vendor は例外で、CLI は不要——`curl` と環境変数の
`OPENROUTER_API_KEY` だけで動きます。

最速:`./install.sh` — 本機の CLI を検出してスキルを接続し、残りのプラグイン
コマンドを表示、実効ルーティングを出力し、最後に対話式設定メニューを
提案します(`--uninstall` で元に戻せます)。インストーラーはシステム言語に
合わせて英/繁中/簡中/日/韓を自動選択(`OMNILANE_LANG=ja` で強制可)。
さらに任意で、各 CLI の指示ファイル(`~/.claude/CLAUDE.md`、
`~/.codex/AGENTS.md`、`~/.grok/Agents.md`、`~/.gemini/GEMINI.md`——パスは
CLI バージョンにより異なる場合あり)へマーカー付きの可逆な
**短い常駐ルーティングリマインダー**を追加できます。非対話インストールは
`OMNILANE_HOOKS=all|none|claude,codex` を指定。

職長（Foreman）の完了通知には Claude Code プラグインのインストールが必要です。スキルのみのシンボリックリンク経路では完了通知が配信されません。このチェックアウトからプラグインをインストールするには次を実行します:

```bash
claude plugin marketplace add <path to this repo>
claude plugin install omnilane@omnilane
```

再インストールでは既存のマーカー区間を同じ位置で置換し、前後のバイトを保ちます。
区間がない場合のみ末尾に追加します。委任が必要なときに `SKILL.md` を読み、
実効ルーティングは `omnilane list` で確認する短い案内です。

`./install.sh --check` は変更せずドリフトを検査します。インストールまたは
`--uninstall` に `--dry-run` を加えると所有対象の操作を事前表示します。
インストーラー所有のリンクとマーカー付きリマインダーを戻すには、
`./install.sh --uninstall` を実行します。

- **Claude Code**:プラグインとしてインストール(`/route`、`/route-jobs`
  コマンドに加え、セッション開始時にルーティングリマインダーを自動注入する
  `SessionStart` フック付き。CLAUDE.md の編集は不要)、または
  `skills/omnilane` を `~/.claude/skills/` へ。
- **Codex**:`skills/omnilane` を `~/.codex/skills/` へ配置/リンク。
- **Grok Build**:`grok plugin install <このリポジトリ> --trust`
- **Antigravity**：[独立したプラグインをビルドし、厳格な検証後にインストール](docs/antigravity-plugin.md)。

### MCP サーバー

`omnilane mcp` は依存ゼロでローカル実行される MCP stdio サーバーを起動し、
MCP 対応ホストがスキルの導入やルーティングリマインダーなしで omnilane を
発見・呼び出しできるようにします。ホスト側の設定でインストール済み CLI を
指定してください:

```json
{
  "mcpServers": {
    "omnilane": {
      "command": "omnilane",
      "args": ["mcp"]
    }
  }
}
```

サーバーは `route` に加えて、読み取り専用の照会ツール `list_lanes`、`explain`、`validate`、`dry_run`、`jobs_list`、`jobs_status`、`jobs_result`、`jobs_stats`、`jobs_audit`、`doctor` を公開します。
`route` のデフォルトは読み取り専用の `advise` モードで、`work` を選ぶ呼び
出しには明示的な `workdir` が必須です。

実行時に必要なのは Node.js のみ(npm パッケージは不要)。npm 派なら
`npm install -g omnilane` で MCP サーバーごと CLI をインストールできます。

## ⚙️ カスタマイズ

三層、すべて任意:

1. **対話メニュー** — `scripts/configure.sh` が設定可能なレーンを表示し、レーンごとに
   ベンダー → モデル → エフォートを選択(候補リスト+自由入力)、結果を
   `~/.omnilane/routing.local.yaml` に書き込みます。複数ベンダーの `consult`
   は意図的に除外されるため、変更する場合は手動編集します。
2. **`~/.omnilane/routing.local.yaml`** — 手書きのオーバーライド。
   書式は `routing.yaml` と同じで、ローカルが優先。
3. **`~/.omnilane/local.sh`** — マシン固有のバイナリパス、プロキシ、認証
   ラッパー。全ランナーが読み込み、コミットされません。

確認はいつでも:

```
scripts/dispatch.sh --list     # 実効テーブル(フォールバック解決を注記)
```

## 📖 コマンドリファレンス

```
omnilane list | route … | jobs … | configure
eval "$(omnilane completion bash)"
source <(omnilane completion zsh)
omnilane completion fish | source
omnilane mcp
omnilane release-audit [--target VERSION] [--json]
omnilane ui start
omnilane ui status
omnilane ui url
omnilane ui stop
omnilane doctor [--json] [--strict] [--probe V [--probe-timeout SEC]]
omnilane benchmark [--json] [--run] [--vendor V] [--cost-per-call V=USD]
dispatch.sh [--background] [--live|--single-shot] [--dry-run] [--thread NAME] [--mode advise|work|sysops] [--workdir DIR]
            [--vendor V] [--model M] [--effort E] [--timeout SEC] [--job-timeout SEC]
            [--caller-context FILE | --operator-asserted-human]
            LANE "TASK"
dispatch.sh [--json] --list [--json]
dispatch.sh [--json] --explain LANE [--json]
dispatch.sh [--json] --validate [--json]
jobs.sh [--json] {list | status ID | result ID}
jobs.sh [--json] list [--lane L] [--vendor V] [--status running|done|dead|pending|cancelled|expired]
jobs.sh wait ID [--timeout N]
jobs.sh cancel ID
jobs.sh rm ID
jobs.sh [--json] stats [--last N] [--lane L] [--vendor V]
jobs.sh [--json] recommend [--last N] [--lane L] [--min-samples N]
jobs.sh audit [--last N] [--json]
jobs.sh prune [--keep N] [--older-than DAYS] [--apply]
configure.sh
omnilane configure set LANE SPEC
omnilane configure get LANE
omnilane configure unset LANE
omnilane configure list
omnilane configure diff
```

`configure diff` は両方の表示で `local.sh` の同じマシン固有の利用可否設定を保持し、ローカルバイナリの設定欠落ではなくルーティング上書きの差分を比較します。 どちらかの確認に失敗すると、比較結果を表示せず、その終了ステータスを返して失敗した段階を示します。

`configure get` は確認に失敗した場合、その終了ステータスを返し、部分的なデータを返したりレーン不明と誤報したりしません。`configure list` は存在確認のエラーを報告します。上書きが本当に存在しない場合や空の場合は従来どおり成功します。

`configure set` は一時候補を検証してから公開し、既存ファイルのパーミッションを維持します。既存ルーティング内容の読み取り失敗、予期しない検証処理の失敗、対象レーンの構造エラーでは既存設定を変更しません。利用可否の警告や他レーンのエラーの扱いは従来どおりです。

`configure unset` は読み取りと絞り込みを完了してから、従来どおり既存の保存先へ書き込みます。読み取り・絞り込みの失敗では元の内容を変更しません。書き込みの失敗は報告しますが、ロールバックは保証しません。

Bash・Zsh・Fish の補完には、文書化されたトップレベル、ゴール、ジョブのコマンド群が含まれます。補完を選んでもコマンド文字列を入力するだけで、ジョブ操作は実行しません。

`--vendor` を指定しない場合、`benchmark` は有効なルーティング一覧からベンダーを取得し、表示用の `unavailable` を除外します。対象ベンダーが残らない場合は未設定の診断を表示して終了コード 2 を返します。既定は引き続きプロバイダーを呼び出さないドライランです。

ジョブの `list` と `status` は同じ観測状態を使います。`dead` は、終了コードが記録されておらず、ワーカーの PID が無効または存在しない状態です。`--status running` から除外され、`--status dead` で選択できます。`result` は稼働中とは表示せず、終了コード未記録と報告します。PID がまだない起動中のジョブは従来どおり `running` で、終了コードを推測しません。

バックグラウンドジョブには Perl による監視が必要で、キャンセル時に監視対象のプロセスグループを停止します。
監視自体はジョブ全体の期限を追加しません。適用されるタイムアウト設定がない場合、メタデータは `job_timeout: null` のままです。
監視下の呼び出し単位のタイムアウトは Perl alarm を使い、142 を返す場合があります。ジョブ全体の期限切れは 124 を返します。
`jobs close` はプロセスグループの後処理を含めて最大 11 秒待機します。

`--thread NAME` は単発ディスパッチ間で名前付きの Claude、Codex、Grok、
Gemini 会話を継続します。0.33.0 ではベンダー、モデル、effort、物理 workdir
を固定します。ローカル状態は `jobs.sh threads`、`threads show NAME`、
`threads rm NAME` で管理でき、削除してもベンダー側のセッションは残ります。

終了コード:`2` 使い方エラー(無効なベンダー、または指定ベンダーがレーンに
ない場合を含む)、`3` レーン無効(off)、`4` チェーン内に利用可能な CLI がない、
または設定済みの指定ベンダー CLI が利用不可、`5` Round 1 の成功投票者不足、
`6` Round 2 の反論全失敗、`86` ネストディスパッチ拒否、`87` ロック待ちタイムアウト、
`124` ジョブ全体タイムアウト。
それ以外はワーカー自身の終了コードを透過。

バックグラウンドジョブには、プロセスグループ全体を取り消すための Perl 監視プロセスが必要です。監視だけではジョブ全体の期限は追加されず、未設定の `job_timeout` は `null` のままです。呼び出しごとの制限は別の `scripts/lib/call-timeout.pl` が管理し、期限切れは 142、ジョブ全体の期限切れは 124 を返します。`jobs close` はグループの後処理を含めて最大 11 秒待ちます。

監視対象はランダムな `OMNILANE_JOB_TOKEN` と `OMNILANE_JOB_ID` を継承します。取消・ジョブ全体の期限切れ後は、完全一致のトークンを持ち、ジョブより後に起動したプロセスも確認し、`setsid` などでグループを離れた残存プロセスを処理します。通常終了時は数えるだけです。`jobs --json status` は `"leftovers":{"reaped":N,"remaining":M}` を返し、通常表示も残存時に `leftovers=M` を付けます。macOS の `/bin/bash` など環境を隠すプラットフォームバイナリや、環境を消したプロセスはこの方法では検出できません。

### キャンセル後またはジョブ全体のタイムアウト後に確認する

キャンセルの終了コードだけでは残存プロセスがないとは言えません。個別のジョブについて、以下をすべて確認してください:

```sh
JOB_ID='<the-job-id>'
omnilane jobs cancel "$JOB_ID"
omnilane jobs --json status "$JOB_ID"
JOB_DIR="${OMNILANE_HOME:-$HOME/.omnilane}/jobs/$JOB_ID"
WORKER_PID="$(cat "$JOB_DIR/pid")"
ps -o pid=,ppid=,pgid=,lstart=,stat= -p "$WORKER_PID"
```

`omnilane jobs --json status JOB_ID` で実際の終了コード（通常、キャンセルは 143、ジョブ全体のタイムアウトは 124）と `leftovers.remaining` を確認してください。完了インボックス記録が有効な場合、ジョブのインボックス受領記録も同じ結果を報告する必要があります。受領記録は結果を記録するものであり、それ自体はプロセス停止の証明ではありません。ゼロだけが監督プロセスの最終走査時に残存なしを意味し、非ゼロ、欠落、`unknown` は同じ意味ではありません。再走査は 2 秒の枠内で行い、最後の KILL は PID と開始時刻を再確認します。[確認コマンドと制限事項](README.md#verify-cleanup-after-cancellation-or-whole-job-timeout)。

`jobs recommend` は検証済み公開メタデータと終了コードだけを読み、成功率・サンプル数・名前の順に並べます。既定では完了ジョブが三つ以上必要で、タスクや結果の本文を読まず、ルーティングも変えません。`doctor --probe V` だけが時間制限付きの advise 呼び出しを一度行い、可用性・モデル・所要時間・応答バイト数だけを返します。`--probe` なしではオフラインです。`benchmark` は `benchmarks/workloads.tsv` を使い、既定では予行のみです。`--run` で初めてベンダーを呼び、費用は指定した `--cost-per-call` だけに基づく見積もりです。

`arbitrate` は既定で無効です。`routing.local.yaml` に `arbitrate: vote codex,claude,grok -` を設定するか、メニューで codex／claude／grok／gemini から 1–4 名を選びます。ラウンドごとに各投票者を一度呼び、呼び出し元が意見をまとめます。強度欄を `2` にすると相違点を議論するラウンドを追加します。`arbitrate: exec /path/to/script -` も使用でき、スクリプトは `MODE WORKDIR EFFORT PROMPT_FILE OUTPUT_FILE` を受け取り、`OUTPUT_FILE` に判断を書きます。インターフェースは `scripts/runners/run-exec.sh` を参照してください。

## 🎭 モード

- **advise（既定）**: ローカル読み取り専用分析。対応ベンダーのネイティブ検索ツールとモデル接続は使用可能ですが、変更ツールは制限します。X／ウェブ検索機能が全ベンダーで同等とは限りません。
- **work**: ファイル編集とコマンド実行を明示した `--workdir` 内に制限し、エージェントツールのネットワークを無効化します。モデル接続は維持します。強制境界が未対応ならモデル起動前に停止し、sysops へ暗黙に移行しません。
- **sysops**: 派遣ごとの明示指定でツール、ファイル、ネットワークの制限を解除します。レーンの既定値にはせず、タスクに許可する操作を記載します。

CLI で `--workdir` を省略すると呼び出し元の現在のディレクトリを使いますが、タスク指示では明示してください。MCP `route`／`dry_run` の work インターフェースでは、別途明示的な `workdir` が必要です。

Codex と Claude は三つのモードに個別のポリシーを適用します。Agy advise／sysops は認証を置き換えず、独立したセッション設定を使用します。Agy 1.1.27 work は検証済みの四つのツールとネイティブ端末サンドボックスを使い、新規／再開の限定検証で作業領域内の読み書き、編集、ビルドと領域外書き込み拒否を確認しました。外部一時ファイル／キャッシュの読み取りも制限されます。設定は起動ごとに明示的に再生成し、不変とは主張しません。別途、実際の work ライブ／FIFO で二つのターンを実行し、前ターンの読み戻し、領域外書き込み拒否、正常終了とソース不変を確認しました。Grok advise はネイティブツールの許可／拒否規則を使用します。子プロセスのネットワーク隔離が Linux 限定のため、macOS の Grok work はデフォルトで起動前に停止します。Grok ライブは明示的な sysops が必要です。検索の可用性やユーザーフックの影響は実際のツールイベントで検証し、終了コードだけでは証明しません。OpenRouter は advise 専用で、他のベンダーはこの四ベンダー契約に自動的には含まれません。

macOS の Grok work：オペレーターは `routing.local.yaml` にのみ `option.grok-macos-work: unconfined` を追加することで、**隔離なし**の単発 work を有効にできます。既定は無効で、無効時は macOS の work チェーンが Grok をスキップします。有効時は `doctor --strict` が失敗します。詳細は[オプション、リスク、Grok ワーカー用の必須タスクブリーフ](docs/grok-unconfined-work.md)を参照してください。

Grok 1.0.13 の単発 `plain` advise は完全なツールセットで実際の検索、ページ取得、書き込み拒否を検証済みです。内部ウェブツール ID とジョブ専用の MCP 準備状態を使い、フックは無効化しません。既存の空でない `CONTEXT_MODE_MCP_SENTINEL_DIR` は上書きせず、競合としてモデル起動前に停止します。この結果はライブや macOS work の検証には拡張しません。詳細は[日付付き実行時ゲート](docs/model-capabilities-2026-09.md#f-mode-runtime-gate-2026-09-06)を参照してください。

## 🔒 安全機構

- **ネストディスパッチ禁止** — ワーカーの再ディスパッチを拒否
  (`OMNILANE_DEPTH` ガード、終了コード 86)。
- **Codex 直列化ロック** — 同一ターゲットディレクトリへの codex
  ディスパッチはキューイング。クラッシュ残留ロックは所有者 PID で検出し
  安全に奪取。
- **ウォッチドッグ** — 全ワーカーは `timeout`/`gtimeout`、どちらも無ければ
  perl-alarm フォールバック下で実行(素の macOS がこのケース)。上限は
  **CLI 呼び出しごと** に適用され、優先順位は `--timeout SECONDS` > レーン別
  `OMNILANE_TIMEOUT_<LANE>`(例 `OMNILANE_TIMEOUT_HARD_JUDGMENT`) > グローバル
  `OMNILANE_TIMEOUT`(既定 600 秒)。これは呼び出し単位のハングガードであり、
  ジョブ全体の予算ではありません。リトライするベンダー(grok)や vote パネル
  (投票者 × ラウンド)は複数回呼び出すため、総実時間はこの値の数倍になり得ます。
- **ジョブ全体ヒューズ** — 任意の `--job-timeout SECONDS` はロック待ち、
  リトライ、全投票者・ラウンドを一つの process group 監視下で制限します。
  優先順位はフラグ > `OMNILANE_JOB_TIMEOUT_<LANE>` >
  `OMNILANE_JOB_TIMEOUT` > 無効です。ただし Git worktree 外で Codex の
  `work` を実行し、全体上限が未設定の場合だけ、解決済みの呼び出し単位
  ウォッチドッグを自動的に全体ヒューズとして使います（監視機構の上限は
  999999999 秒）。この自動ヒューズには同梱の Perl 監視機構が必要です。利用
  できない場合は警告し、既存の呼び出し単位ウォッチドッグ経路で非 Git work を
  続行します。その経路でも監視ツールがなければ、別途警告します。
  期限切れは監視対象の process group を終了して 124 を返します。
  大規模リポジトリの深い監査は 2–4 時間(7200–14400 秒)、呼び出し単位は
  30 分から始めるのが目安です。ハードコードされた既定値ではありません。
- **バックグラウンドジョブ** — `--background` ワーカーは独立した process
  group で動き、呼び出し元の終了後も生存。kill された場合は終了コードを
  記録し、`jobs.sh status` が `dead` を報告。
- **タスク全文の転送** — API 専用ターゲットには全文を送信し、提供元のコンテキスト長エラーは終了コード 2 で報告します。Claude、Codex、Grok、Gemini、vote は転送上限を超えると、作業ディレクトリの `.omnilane-tmp/job-<UUID>/` に全文を保存し、バイト数と SHA-256 付きの参照を送ります。ネイティブ引き継ぎと `--inherit` にも同じバイト検査を適用し、その他は超過を拒否します。全層の暴走入力ガードは 1,048,576 バイトで、モデル容量の保証ではありません。`--dry-run` は何も保存せず、ファイル経由になる場合だけ層を表示します。保存ファイルと API 専用ターゲットへのリクエスト本文は、stdin のタスクを末尾の改行まで 1 バイトも変えずに保持します。引数形式のタスクは main と同じで、タスクファイルを読む runner（Codex、Grok、exec、API 専用）は `task.txt` が付け足す改行 1 つを受け取り、1 つの CLI 引数として渡す runner（Claude、Gemini、OpenCode、Kimi、Qwen）とライブの最初のメッセージでは末尾の改行が落ちます。ディレクトリは 0700、ファイルは 0600。ジョブまたはスレッドの各ターン終了時に削除し、ライブ追加入力はクローズまで保持します。投票の第 2 ラウンドで短縮できるのはモデルの意見だけです。[転送仕様](docs/task-transport.md)を参照してください。

## 📬 ライブメールボックス

呼び出しごとの `--timeout` は常駐セッション全体を対象とし、ターン完了で時計は停止・リセットされません。Claude と Gemini では、送信済みの全ターンがベンダーの SUCCESS となり、使用可能な出力がある場合だけ、回答後の期限切れを成功とします。末尾に `closed by per-call timeout after Ns; last turn completed` が付き、Gemini の末尾の取消エラーも完了済みターンを覆しません。未回答ターンがあれば終了コード 142 と `CALL_TIMEOUT` を維持し、`jobs.sh stats` は `failed` と `call_timed_out` の両方に数えます。回答を読んだら早めに `jobs close ID` で閉じるか、一回限りのバックグラウンド作業には `--single-shot` を使ってください。

ライブメールボックスは、1 回で完結するディスパッチとは別の、対応モードで利用できる常駐バックグラウンド実行です。フォアマンが `--background` で開始し、実行中にも追加の指示を送れます。終わったらフォアマンが `jobs.sh close ID` で閉じます。放置しても常駐し続けるわけではなく、アイドル上限または設定済みのジョブ全体タイムアウト（`--job-timeout`）に達すれば終了します。

```bash
scripts/dispatch.sh --background --vendor claude hard-judgment "タイムアウトしたテストを確認する"
# dispatch が表示したジョブ ID を $ID として保存
scripts/jobs.sh send "$ID" "リトライ経路も確認してください。"
scripts/jobs.sh watch "$ID"
scripts/jobs.sh tail "$ID" --lines 20
scripts/jobs.sh close "$ID"
scripts/jobs.sh retry "$ID" --background
```

フォアグラウンドのディスパッチと `jobs retry` は、ジョブが失敗した場合も保存済みの公開出力を表示し、その非ゼロ終了コードを返します。バックグラウンドのディスパッチは従来どおりジョブ ID を出力します。

`watch` は `$JOB_DIR/events.jsonl` を追跡し、`tail` は `out.txt` を読みます。Claude と Gemini は対応モードで既存の自動ライブ動作を維持します。Codex／Grok は既定で単発となり、`--background --live` の明示指定が必要です。ACP が制限モードの境界を強制しないため、Grok の advise／work ライブ要求は起動前に停止します。非対応ベンダーへのライブ要求は即時失敗します。`--single-shot` は単発実行を強制します。`--idle-timeout SECONDS` の既定値は 900 秒で、`0` でアイドル上限を無効化します。

Grok のライブには明示的な `--mode sysops` が必要です。作業ディレクトリの既定値は現在のディレクトリで、`--workdir DIR` で指定できます。

アイドル中は API 呼び出しも料金も発生しません。既定では、新しい受信メッセージまたは結果イベントが 900 秒間なければ worker が自動で終了し、ジョブ全体タイムアウトは外側の上限として残ります。やり取りが終わったら早めに `close` できます。終了済み、またはライブでないジョブへの `jobs.sh send` は明確なエラーで失敗します。送った後に追跡しない作業、ライブ対応していないベンダー、クリーンな状態からの再実行が必要な場合には使わず、新しいディスパッチ（または完了後の `retry`）を使ってください。

## 🎯 ゴールオーケストレーション

`omnilane goal` は、フォアマンが進行する作業台帳です。ループを担当するのは、ゴールを開いたエージェントセッションまたは端末の利用者です。ジョブをディスパッチし、完了受信箱または `omnilane jobs wait` で結果を受け取り、次のジョブを判断して繰り返します。ジョブ数と経過秒数の予算はデフォルトで無制限です。`--budget-jobs N` または `--budget-seconds S` を指定した場合に限り、対応する上限が有効になります。omnilane は記録だけを担い、各 goal dispatch の前に呼び出し元が指定した上限とデフォルトで有効な同一失敗のヒューズを検査し、フォアマンがゴールを閉じるときにレポートをまとめます。

```bash
GOAL_ID="$(omnilane goal open "不安定な決済統合を修正する" \
  --budget-jobs 4 --budget-seconds 900 --workdir /path/to/repo)"
JOB_ID="$(omnilane goal dispatch "$GOAL_ID" --single-shot --mode work hardest-coding \
  "決済エラーを再現し、最小修正を実装して検証する")"
omnilane jobs wait "$JOB_ID" --timeout 900
omnilane jobs result "$JOB_ID"
```

成功を記録したりゴールを閉じたりする前に、wait の終了コードと `omnilane jobs result "$JOB_ID"` を確認し、変更を検証してください。

```bash
omnilane goal note "$GOAL_ID" "決済統合テストが成功した"
omnilane goal close "$GOAL_ID" --summary "決済統合は安定した"
```

更新が中断された場合、失敗回数は永続化されたジョブ記録から再構築され、重複計上されません。`goal close` はレポートの保存後にのみ目標を閉じます。保存に失敗した場合は、原因を修正してから再試行できます。

目標が使用中の場合は、読み取り専用のロック所有者診断を表示し、終了コード 75 を維持します。ロックは自動削除されません。記録された PID だけでは所有権を証明できないため、復旧前に手動確認が必要です。

目標の状態とレポートは、`dead` と `missing` を実行中とは表示しません。状態の根拠を取得できない、または整合しない場合は `unknown` とし、終了コードや失敗回数を捏造しません。各ジョブの秒数は投入後の経過時間であり、実稼働時間ではありません。目標の予算は変わらず、未完了ジョブごとに最大二秒のローカル状態確認を一回行います。

完了済みジョブのファイルを通常の操作で削除しても、目標には検証済みの終了コード、完了時刻、完了までの経過秒数が残ります。状態とレポートは別途 `artifacts=missing` と表示します。完了記録のないジョブは missing または unknown のままで、削除によって終了結果を作り出すことはありません。

目標へのディスパッチは、先に意図を記録してジョブ枠を一つ予約します。起動前に一回限りの起動権記録で意図と生成されたジョブ ID を結び付けます。`spent_jobs` は記録済みジョブ数、`reserved_jobs` は未解決の送信数です。未解決または破損した記録がある間は、新しいディスパッチと終了を拒否します。照合は記録を修復するだけで、ジョブの起動、終了コードの推測、不明な送信の再実行は行いません。

スレッド付きの目標ディスパッチでは、stdout は正確なジョブ ID のみです。ID の検証後、対応するスレッド通知を stderr に表示します。直接のバックグラウンドディスパッチは、従来どおり通知と ID を stdout に出力します。

`goal dispatch` はバックグラウンドジョブを起動するため、`--dry-run` はサポートしていません。このオプションはゴールの状態を変更する前に拒否されます。ルーティングをプレビューするには、`omnilane dispatch --dry-run [options] LANE "TASK"` を直接使用してください。 直接のプレビューはゴールの作業ディレクトリを引き継がないため、必要なら `--workdir DIR` を指定してください。

保存された目標予算には JSON 整数を使い、真偽値や数値文字列は受け付けません。任意の上限は引き続き `null` または 1..999999999、カウンターは対応範囲内の非負整数です。不正なフィールドは台帳更新やディスパッチの前に拒否します。作業ディレクトリのパスにタブ、CR、改行、NUL は使えません。通常の空白と Unicode は使用できます。

ディスパッチのエラーや結果の消失後は、再送信の前に `goal status` を確認してください。同じコマンドでも新しい送信は別の意図となるため、保証は意図ごとの最大一回の起動であり、同一コマンド全体の重複排除ではありません。照合には有効な既存のワーカー PID または終了コードの証拠が必要です。照合前にそれを削除すると予約は未解決のままです。照合済みの目標履歴はジョブファイルの削除後も残り、既存の目標も読み取れます。古いロックや不明な意図の自動復旧は行いません。

バックグラウンド処理の終了処理中は、HUP/TERM によって確定した終了コードが変更されません。完了フックは配信済み記録を除外し、読み取り不能の通知を含めて、プロンプトごとに最大十件を配信します。

ゴールの状態は `$OMNILANE_HOME/goals/<goal-id>/` に保存されます。`goal status` では、予算使用量、ヒューズ作動回数、各ジョブから順次届くメタデータと終了状態を確認できます。`goal close` は `report.md` を書き、そのパスを表示します。手順が明白な単一タスクは直接ディスパッチしてください。予算フラグを指定した場合、その上限は厳格な制約であり、完了を保証するものではありません。

## ❓ FAQ

<details>
<summary><b>これらのサブスクは全部必要ですか?</b></summary>

<br/>

いいえ。各レーンはフォールバックチェーンで、実際にインストール済みの最初の候補が
使われます。サブスクが一つなら表全体がそのベンダーに収束し、チェーン内に何も無い
レーンはエラーではなく単にオフになります。`omnilane doctor` で今このマシンが実際に
到達できる先が分かり、`routing.local.yaml.example` にはよくある状況向けの
スタータープロファイル(Claude のみ、Codex 中心、Codex 無し)が入っています。

</details>

<details>
<summary><b>omnilane は私のコードを新しい送信先へ送りますか?</b></summary>

<br/>

新しい送信先は増えません。ディスパッチはすでにインストールしログイン済みの
ベンダー CLI を呼ぶだけなので、コードが届くのは元から使っているベンダーだけです。
ランナーはサブスク制 CLI を呼ぶ前に API キーの環境変数を取り除くため、残っていた
キーによって従量課金へ黙って切り替わることもありません。唯一の例外は direct-API
ベンダー群(`openrouter`、`deepseek`、`zai`、`mistral`、`groq`、`cerebras`)で、
これらは定義上あなたが設定したキーでそのプロバイダーの API を呼びます——いずれも
advise 専用で、ファイルを編集しません。

</details>

<details>
<summary><b>0.63.0 では Fable 5.2、Carbon、Opus 5.5、Sol は難しいレーンでどう並びますか?</b></summary>

<br/>

スナップショット `aa-v5.0.1-2026-11-13-v2`（AA Intelligence Index v5.0.1）では、6 つの価値レーンすべてで `scripts/aa_rebaseline.py value` のチェーン全体を先頭に置き、残りの採点済み候補を従来の相対順で後ろに続けます。

- **`hard-judgment`：** Claude Fable 5.2 xhigh（62 点、Claude Code 2.1.321 以降が必要）が HLE（0.689）、Briefcase analytical Elo（1927）、CritPt（0.357）のすべてでチェーン内最高となり、Fable 5.2 medium、low が続きます。最初の Codex 行である GPT-6.1 Sol xhigh（9 番手）はそれぞれ 0.526、1691、0.317 です。
- **`hardest-coding`：** Gemini 4 Carbon High（60 点、Terminal-Bench 4.0 0.618、AA インデックス 1 回あたり約 $2,020）と Carbon Low（54 点）が価値枠の先頭に立ち、3 番手に Claude Opus 5.5 high（52 点、Carbon 未証明ホストでの第一候補）が続きます。Fable 5.2 xhigh（Terminal-Bench 0.616、SciCode 0.656、約 $11,742）は 10 個の価値枠の直後にある 11 番手フォールバック先頭に置かれ、GPT-6 Astra xhigh（12 番手、約 $3,746）と Opus 5.5 xhigh（13 番手、約 $4,766）が続きます。
- **その他の再順位価値レーン：** GPT-6.1 Sol xhigh（52 点）が `bulk-mechanical` の先頭、Claude Sonnet 5.5 xhigh（50 点）が `taste-final` の先頭、Gemini 4 Carbon Medium（58 点、次いで Opus 5.5 high）が `ui-draft` の先頭、GPT-6 Astra medium（52 点）が `long-context` の先頭になり、Astra xhigh（55 点）は引き続き `consult` の第一候補です。Carbon と Hydrogen には `omnilane resign` によるホスト証明が必要です。変更前後の全チェーンと測定値は [`docs/reports/aa-lane-rerank-2026-11-13.md`](docs/reports/aa-lane-rerank-2026-11-13.md) と [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md) にあります。

</details>

<details>
<summary><b>なぜどのレーンも <code>max</code> を使わないのですか?</b></summary>

<br/>

effort はタスクごとに選ぶもので、高いほど良いとは限りません。2026-11-10 の並べ替え
以降、`hardest-coding` を含めてどのレーンのチェーンにも `max` の行はありません。
各レーンはコスパ優先で並んでおり、`max` は最も高価なわりに伸びが小さいためです
（Fable 5.2 は max で 65 点、xhigh で 62 点）。`max` は `--effort max` で明示すれば
今も使えます。明示した `--model` と `--effort` は常にこれらの既定より優先されます。

</details>

<details>
<summary><b>レーンの第一候補 CLI が無いときはどうなりますか?</b></summary>

<br/>

ディスパッチはチェーンを辿り、手元にある最初のベンダーを使います。コールを消費
せずに判断を確認できます:

```bash
scripts/dispatch.sh --explain hardest-coding   # 候補ごとのトレース
scripts/dispatch.sh --list                     # 実効表の全体
scripts/dispatch.sh --dry-run hardest-coding "…"   # 解決済みプラン、プロバイダー呼び出し無し
```

</details>

<details>
<summary><b>ディスパッチされたワーカーはファイルを編集できますか?</b></summary>

<br/>

依頼した場合のみです。ディスパッチの既定は読み取り専用の `advise` で、ベンダーごとに
実装されています(読み取り専用サンドボックス、またはネイティブツール権限)。
範囲を限定した編集では `--mode work` と明示的な `--workdir` を指定してください。
work は指定ディレクトリ内の変更に限定し、モデル接続を維持したままツールのネットワークを無効化します。
`--mode sysops` は Codex、Claude、Grok、Agy それぞれの独立した完全アクセス政策で、
work の別名ではありません。サービス管理など、work の境界を超える操作をタスクが明示的に許可する場合に使います。
ディスパッチごとの明示指定のみで、レーンの既定値にはなりません。
ワーカー自身は再ディスパッチできません——深度ガードが終了コード 86 で入れ子の
ファンアウトを拒否するため、一つのコマンドがエージェントの連鎖に膨らんでクォータを
食い潰すことはありません。

</details>

<details>
<summary><b>ディスパッチが拒否されました。どの拒否ですか？</b></summary>

<br/>

3 つのコードには 3 つの異なる対処があります。まず `omnilane doctor` を実行して
ください。その `transport-overlay` チェックが、問題はこのマシンの設定なのか
リクエストなのかをすぐに示します。

`missing-caller-context` — 識別情報がゲートに届いていません。人間は
`OMNILANE_AA_OPERATOR_ASSERTED_HUMAN=1` または `--operator-asserted-human` を
使います。モデルは通常何もしなくてよく、dispatch が起動元の CLI から識別情報を
読み取ります。読み取れない場合は `omnilane whoami` を実行してください。渡すべき
`--caller-context FILE` を出力するか、読み取れない理由（`--effort` 未指定、モデル
エイリアス、スコア行なし）を示します。モデルは人間向けの免除を自称してはいけません。

`runtime-mapping-unverified` — 識別情報は正しく、**ターゲット**にホストローカルの
リクエストセレクタの証明がありません。未プローブか、プローブが失敗しています。
`omnilane doctor` と `--json` は未検証行を `WARN` として表示します。ID、要求・観測した
モデルと強度（記録がある場合）、失敗の分類と理由、最終プローブ時刻、証拠のパス
（内容は非表示）、次の手順を確認できます。環境要因には
`omnilane resign --retry-failed --vendor VENDOR` を案内します。確定的な失敗は自動再試行せず、
要求・CLI・プロバイダーの対応を調べます。証拠破損時は対象パスと、正常なバックアップからの
復元または新しいディレクトリへの明示的な再プローブを案内します。利用上限による拒否は上限が解消するまで続きます。

`invalid-policy-input` と "transport contract evidence changed" — 上記のいずれ
でもありません。overlay 自体が読み込めないため、**すべてのベンダー**が拒否され
ます。よくある原因はベンダー CLI の更新です。overlay は各ベンダーの実行ファイルと
ランナースクリプトのハッシュを固定しており、Codex と Claude の証拠パスは
バージョンディレクトリを含むため、更新ではダイジェストが変わるのではなく
ファイルが消えます。タグ付きの証拠は自分のベンダーだけを降格させ、プローブ
マニフェストのようなタグなしの証拠はゲート全体を閉じます。doctor がファイルと
ベンダーを示し、出所が承認済みなら `omnilane resign` がリクエスト 0 件で再固定し（その後のディスパッチで各行を確認）、再署名の手順はディスパッチスキルにあります。

`target-above-effective-ceiling`——どこも壊れていません。ターゲットのスコアが
呼び出し側より高いだけです。`required_caller_effort` には、呼び出し側のセッションに
必要な effort が入ります。`caller_degraded` が付いた呼び出し側は、effort を記録
しないハーネス（Codex のハートビート自動化など）から起動されたもので、そのモデルの
最低ラインとして扱われます。

</details>

<details>
<summary><b>マッピングの証拠ティアは何を意味しますか？</b></summary>

<br/>

プローブが「誰が応答したか」をどれだけ確実に突き止めたかを示します。ディスパッチ
できるかどうかには影響しません。

`billed-model`——プロバイダーが課金対象のモデル名を返したもの。Claude は
`modelUsage` に、grok は `--output-format json` で同じように返します。これは
プロバイダー側の領収書にあたります。

`client-echo`——CLI が要求したモデルを記録しており、それがリクエストと一致した
もの。Codex はセッションのロールアウトに、agy は `cli.log` に書きます。これは
CLI 側の注文控えで、プロバイダーの領収書ではありません。リクエストが意図どおりに
出たことは証明しますが、誰が応答したかまでは証明しません。

`selector-only`——CLI がセレクターを受け付けただけで、それ以上の報告がないもの。
v0.42.6 より前にプローブしたマッピングはすべてこれになります。ディスパッチは
できますが、3 つの中で最も弱く、`omnilane doctor` が再プローブする価値のある
ベンダーを示します。

どのティアも上流プロバイダーの身元を保証するものではなく、どれもレーンを拒否する
ことはありません。ティアはベンダーではなくプローブの結果から決まるため、CLI が
課金モデルを報告するようになれば、omnilane を変更しなくても次回のスイープで
昇格します。

</details>

## 📊 デフォルト値と出典

0.63.5 の承認済みスナップショットは `aa-v5.0.1-2026-11-19-v2`（実測 88 件、派生スコア 22 件、別名 68 件、比較 3 件）です。[承認根拠](docs/reports/aa-rebaseline-2026-11-19-v2.md) · [同梱チェーン](routing.yaml)。

0.63.0 当時のベースライン：

デフォルトのレーン割当は Artificial Analysis Intelligence Index v5.0.1 の
スナップショット `aa-v5.0.1-2026-11-13-v2`（2026-11-14 に運用者が承認）
に基づきます。2026-11-10 の AA モデルページ 85 件と 2026-11-13 の Gemini 4
Hydrogen ページ 4 件を統合したもので（実測行 75 件に加え、レーンに入らない
明示指定専用の派生上限 23 件）、6 つの価値レーンはこのスコアとレーンごとの指標に
基づく `aa_rebaseline.py value` チェーンを先頭に置き、v5.0.1 で採点されなくなった
行は旧スコアを引き継がずに外しています（[再ベースライン](docs/reports/aa-rebaseline-2026-11-13-v2.md) ·
[全レーン再順位](docs/reports/aa-lane-rerank-2026-11-13.md)）。
これは意見であって法則ではありません——設定メニューと
`routing.local.yaml` はそのためにあります。ベンチマークごとの但し書きを含む
作業ノートは [`docs/model-capabilities-2026-09.md`](docs/model-capabilities-2026-09.md) にあります。

## ⚠️ 既知の制限

- **Antigravity の print モードにおけるツール呼び出しは現行 CLI ビルドで
  不安定**(拒否または invalid-argument)。long-context レーンの本来の用途
  (本文をタスクに貼り込む長文統合)には影響しません。
- **Grok の推論強度：**明示的な `low`、`medium`、`high`、`xhigh` は `--reasoning-effort` で CLI に渡します。`-` は CLI の既定値を使います。要求する組には完全一致のスコア行とローカルの転送検証が必要です。

- **Git 管理外でも Codex の work は利用できます。** 一部の Codex CLI は
  Git worktree 外で停止する可能性があるため、上記の自動ヒューズがこのケースを
  制限し、監視対象の process group を終了します。Omnilane は `git init` を自動実行せず、
  リポジトリの作成も要求しません。

## ⬆️ アップグレード時の注意：旧版で開始したジョブ

`jobs close` と `jobs cancel` は、`ps` の開始時刻が `pid.start` または `inbox.holder.pid.start` と一致した場合だけシグナルを送ります。旧版のジョブにはこのファイルがないため、PID が使用中ならシグナルを送らず 1 を返します。`ps -o lstart=,command= -p PID` で確認し、本当にそのワーカーである場合だけ、人間が `kill -USR1 PID` で閉じるか `kill -TERM PID` で取り消してください。別のプロセスなら触れず、元のワーカーが消えていればジョブディレクトリを手動でゴミ箱へ移せます。PID が消えている場合は従来どおりで、旧ジョブの `status`、`wait`、`rm` は `kill -0` の結果を使います。アップグレード後に開始したジョブは影響を受けません。

これらと `jobs wait`、`jobs rm`、`dispatch` には動作する `ps` が必要です。macOS サンドボックスが `/bin/ps` を禁止すると拒否され、`--caller-context` があってもジョブを開始しません。終了コードが記録済み、または記録された PID が `kill -0` で消滅確認できる場合は回答できます。通常のターミナルを使うか、利用環境の権限手続きでサンドボックス外実行を承認してください。PID を確認できないことは、プロセスが終了した証拠ではありません。

開始時刻ファイルが不正で PID が生存している場合、`status` は `unknown (invalid start time file)` と表示し、`wait`、`cancel`、`close`、`rm` は拒否します。まず上記の `ps` で確認してください。生存 PID の開始時刻が記録と違う場合は別プロセスとみなし、`status` は `dead (worker gone, no exit recorded)`、`cancel` は `not running` と表示してそのプロセスを残します。標準エラーに比較コマンドも表示します。

## 🌱 ステータス

omnilane は 13 のディスパッチベンダーを備えます——4 つのハーネスネイティブ
(codex、claude、grok、gemini)、3 つの集約/オーバーフロー CLI(kimi、qwen、
opencode)、そして CLI 不要の OpenAI 互換 direct-API ベンダー 6 つ(openrouter、
deepseek、zai、mistral、groq、cerebras)——すべて統一 runner 契約と契約テスト
付き。Claude Code の `SessionStart` 自動リマインダーと MCP stdio サーバー
(`omnilane mcp`)も同梱。direct-API と集約系の runner はフェイクバイナリで
契約テスト済みです。実モデルでの報告を歓迎します。Grok/Antigravity の
コマンドシェル挙動は CLI バージョンで変わる可能性があります。issue と PR を
歓迎します。

プロジェクト文書：[コントリビューション](CONTRIBUTING.md) ·
[セキュリティ](SECURITY.md) · [変更履歴](CHANGELOG.md)

macOS の SSH セッションで再署名する場合、まず対象の一つを試験してから探測不能かを判定します。[非 Aqua セッションと環境変数による上書き](docs/transport-overlay.md#non-aqua-probe-sessions)を参照してください。
