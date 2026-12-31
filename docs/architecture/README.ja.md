# アーキテクチャとエンジニアリングガイド

コードの配置、依存関係の追加、配布用アセットの変更を判断するときに使います。
実行手順やトラブルシューティングは[開発ガイド](../development.ja.md)、ツールや進め方を
選んだ理由は[設計判断](decisions.ja.md)を参照してください。

## 標準の設計 { #default-design }

このリポジトリは、インストール可能なパッケージ 1 つと、薄いアプリケーション境界 1 つで
構成されています。

```text
CLI（Typer、設定、ログ） -> コアの処理（値と具体的な例外）
```

`src/template_python/core.py` には、環境、ログ、CLI の副作用を持たない決定的な処理を
置きます。`cli.py` は Typer のコールバックで設定を一度だけ読み込み、ログを構成し、
設定を Click のコンテキスト（`ctx.obj`）に格納してコマンドへ渡し、コアを呼び出します。
`__init__.py` は CLI を import せずに再利用可能な処理と `__version__` を公開し、
`__main__.py` はガード付きのエントリーポイントに限定します。

これにより、ライブラリの利用者は関数を呼ぶだけのために Typer、環境変数の読み込み、
プロセス全体のログ設定を理解する必要がなくなります。

## 変更箇所の早見表 { #where-to-change-code }

| 変更内容 | 主な変更箇所 | テストする契約 |
| --- | --- | --- |
| 再利用する処理 | `src/template_python/core.py` または責務を絞った新しいモジュール | 値、正規化、具体的な例外。`tests/test_core.py` または対応する新しいテスト |
| コマンド、オプション、利用者向けエラー | `src/template_python/cli.py` | 標準出力、標準エラー出力、終了コード。`tests/test_cli.py` |
| 環境設定 | `src/template_python/settings.py` と `.env.template` | 既定値、有効な値、優先順位、拒否。`tests/test_settings.py` |
| ログ設定 | `src/template_python/log.py` | レベルと形式の検証、出力されるレコード。`tests/test_log.py` |
| 公開ライブラリ API | `src/template_python/__init__.py` | CLI を初期化せずに公開 API を import して呼べること |
| ビルドや依存関係の変更 | `pyproject.toml` と `uv.lock` | `make package-check` でインストール後の wheel、`make test-lowest` で下限を確認 |

## 認知負荷を小さく保つ { #keep-the-cognitive-cost-small }

既定の方針は意図的に選んでいます。将来の可能性ではなく、具体的な要件があるときに
変更してください。

| 判断 | 既定の方針 | 見直す条件 |
| --- | --- | --- |
| 新しい処理の置き場所 | 責務を絞ったモジュールに、名前付きの関数として置く | 具体的な外部 I/O の要件があり、アプリケーションのアダプターが必要になった |
| コードを共通化するか | 局所に置き、責務が分かる名前を付ける | 複数の実際の呼び出し元で、同じ安定した動作が必要になった |
| クラスやフレームワークを追加するか | 関数と明示的な引数を優先する | 状態やライフサイクルの管理が必要で、単純な組み合わせでは足りない |
| 依存関係やツールを追加するか | 標準ライブラリと既存のツールを使う | 明確で測定できる不足があり、実行時と保守のコストに見合う |
| 任意のアセットを追加するか | 使わないなら置かない、または削除する | 実際の配布や開発の要件で必要になった |

- 汎用的な `utils` / `common`、基底クラスの階層、サービスロケーター、
  先回りした DI フレームワークは避けます。
- 標準ライブラリと同じ名前のモジュールは作りません（ログ設定は `logging.py` ではなく
  `log.py` に置いています）。
- 入力、出力、責務が分かる名前を使います。小さな処理を理解するために、
  何層もたどる必要がないようにします。
- 値を返すか、具体的な例外を送出します。失敗を成功に見える既定値に変えたり、
  エラーを広く握りつぶしたり、シークレットをログに出したりしないでください。
- 各作業の正式な手順は 1 か所にまとめます。複数のドキュメントやワークフローに
  コマンドをコピーせず、リンクします。

自明でない判断は、問題、最も単純な代替案、選んだトレードオフ、検証方法を
プルリクエストの説明に記載します。その理由を変更後も長く残す必要がある場合は、
[設計判断](decisions.ja.md)に記録します。

## 正本の一覧 { #sources-of-truth }

| 関心事 | 正本 |
| --- | --- |
| メタデータ、依存関係、ツール設定 | `pyproject.toml` |
| 解決済みの依存関係とツールのバージョン | `uv.lock` |
| uv のバージョン範囲 | `pyproject.toml` の `[tool.uv] required-version`（CI の `setup-uv` も参照） |
| 既定の Python / サポートするバージョン | `.python-version` / `requires-python`、classifiers、`.github/workflows/test.yaml` |
| ローカルと CI のコマンド | `Makefile` |
| Git フック | `.pre-commit-config.yaml` |
| 設定スキーマ / 上書き例 | `src/template_python/settings.py` / `.env.template` |
| コンテナの動作 | `Dockerfile`、`.dockerignore`、`compose.yml` |
| スキャナーのイメージ | `tools/compose.yml` |
| 依存関係の更新方針 | `.github/dependabot.yaml` |
| ブランチの保護 | `.github/rulesets/main.json`（適用は手動） |
| ツールと進め方の理由 | [設計判断](decisions.ja.md) |
| AI エージェント向けのルール | `AGENTS.md` |
| ドキュメントのナビゲーション | `mkdocs.yml` |

宣言と、そこから生成されるアセットは一緒に更新します。依存関係の宣言は
`pyproject.toml` で変更し、`uv lock` で `uv.lock` を再生成します。CI は同じ検証を
別に実装せず、Make ターゲットを呼び出します。

## 実行時のルール { #runtime-rules }

- 公開パッケージは、ログ設定や環境変数の読み込みを行わずに import できる状態を
  保ちます。
- コアモジュールは Typer や設定に依存しません。CLI がコアの値と例外を、利用者向けの
  出力と終了コードに変換します。
- `PROJECT_*` 環境変数と任意の `.env` の読み込みは `ProjectSettings` が担当します。
  2 つ目の dotenv ローダーは追加しないでください。コマンドは設定を再度読み込まず、
  コンテキストから取得します。
- ルートロガーの設定は CLI のコールバックで一度だけ行います。ライブラリのモジュールは
  名前付きロガーを取得するだけにします。ログを収集する環境では
  `PROJECT_LOG_FORMAT=json` を使います。
- シークレットは `SecretStr` で宣言します。Typer の整形された例外表示ではローカル
  変数を表示しないため、トレースバックからシークレットが漏れません。
- コマンドは `[project.scripts]` で公開し、`python -m template_python` は補助的な
  実行方法として維持します。

## 品質ゲート { #quality-gate }

[変更内容ごとの検証](../development.ja.md#checks-by-change-type)に従います。
Python の検証では、整形、strict な型、拡張した Ruff のルール（bandit のセキュリティ
ルールを含む）、ワークフローのルール、全テストの分岐カバレッジ 95% 以上を確認します。
さらに wheel と sdist をビルドし、インストールした wheel の CLI、モジュール実行、
`--version` を、ロック済みの実行時依存関係を使う隔離環境で実行します。sdist からのインストールは検証しません。

内部構造に結びついたテストではなく、失敗時を含む外から観測できる契約をテストします。
明示的に互換性を破る変更でない限り、標準出力、標準エラー出力、終了コード、
import 時の動作を維持します。

## セキュリティとサプライチェーン { #security-and-supply-chain }

| 層 | 対策 | 場所 |
| --- | --- | --- |
| ソースコード | Ruff の `S` ルール、CodeQL（`python`、`actions`、security-extended） | `make lint`、`codeql.yaml` |
| シークレット | gitleaks のフック、履歴全体のスキャン、Trivy のシークレットスキャナー、`detect-private-key` | フック、`make secret-scan`、`make security-scan` |
| 依存関係 | プルリクエストが追加する依存関係の dependency review、ロック済みの全パッケージの pip-audit による監査（ハッシュ検証）、Trivy による `uv.lock` のスキャン、クールダウン付きの Dependabot | `security.yaml`、`make audit`、`make security-scan`、`dependabot.yaml` |
| ワークフロー | Actions を SHA で固定、最小限の `permissions`、`persist-credentials: false`、公開用ワークフローではキャッシュを使わない、actionlint と zizmor | `.github/workflows/`、`make lint` |
| コンテナ | ベースイメージと uv イメージをダイジェストで固定、ハッシュ付きロックから `uv sync --locked`、非 root ユーザー、実行イメージに pip を含めない、hadolint、Trivy によるイメージのスキャン | `Dockerfile`、`make ci-test-docker` |
| ブランチ | プルリクエストとチェックの成功を必須にし、削除と force push を禁止 | `.github/rulesets/main.json` |
| リリース | タグとバージョンの一致確認、Python の全検証、公開前のイメージスキャン、SBOM と max モードのプロベナンス、GitHub の artifact attestation | `release.yaml` |
| 全体の健全性 | OpenSSF Scorecard を毎週公開 | `scorecard.yaml` |

`security.yaml` は、プルリクエストではその変更が追加した脆弱性を拒否し、
`make ci-test-security-pr` を実行します。`main`、毎週のスケジュール、手動実行では
`make ci-test-security` を実行します。新しく公開された脆弱性は、コードを変更しなくても
CI の失敗として検出され、無関係なプルリクエストは止まりません
（[理由](decisions.ja.md#vulnerability-gates)）。

## 配布 { #delivery }

- プルリクエストと対象ブランチでは、Python、セキュリティ、CodeQL、コンテナの検証を
  実行します。
- `main` では、英語と日本語のドキュメントを GitHub Pages の成果物として公開します。
- `v*` タグでは `release.yaml` が動き、マルチプラットフォーム（`linux/amd64`、
  `linux/arm64`）のイメージを GHCR に公開し、wheel と sdist を添付した GitHub Release を
  作成します。[リリース手順](../development.ja.md#releases)に従ってください。

リリースワークフローは、まずタグが `v` と `pyproject.toml` のバージョンを連結したものと
完全に一致することを確認し、`make ci-test` を実行します。次にイメージをビルドして
Trivy でスキャンし、SBOM とビルドプロベナンスを付けて push し、GitHub の artifact
attestation を記録します。最後に、最初のジョブでビルドした配布物の attestation を記録し、
自動生成したリリースノートとともに GitHub Release に添付します。タグは PEP 440 に従います。
`v1.2.3` は `1.2.3`、`1.2`、`latest` を公開します。`v1.3.0rc1` のようなプレリリースは
`1.3.0rc1` だけを公開し、GitHub Release もプレリリースとして扱います。成果物は次のように
検証できます。

```shell
gh attestation verify oci://ghcr.io/ks6088ts/template-python:<version> --owner ks6088ts
gh attestation verify <ダウンロードした wheel または sdist> --owner ks6088ts
```

GHCR と GitHub Releases はワークフローの `GITHUB_TOKEN` を使い、ほかの認証情報は
不要です。PyPI と Docker Hub への公開は設定していません。

## テンプレートの導入 { #adopting-the-template }

1. 配布名とパッケージ名を変更します。`pyproject.toml`、`src/`、テスト、`Makefile`、
   `Dockerfile`、`compose.yml`、ワークフロー、`mkdocs.yml`、`tools/compose.yml`、
   `AGENTS.md`、ドキュメントに含まれる
   `template-python` / `template_python` を置き換え、`uv lock` を実行します。
2. `pyproject.toml` の URL、`.github/CODEOWNERS`、`SECURITY.md`、バッジ、
   `mkdocs.yml` のオーナー名を置き換えます。
3. 設定のプレフィックス（`PROJECT_`）を決め、`.env.template` と設定リファレンスを
   更新します。
4. `hello` コマンドと `core.greeting` を実際の処理とテストに置き換えます。
   `--version` と `config` は残します。
5. 使わない任意のアセットは、依存関係、Make ターゲット、ワークフロー、リンクと一緒に
   削除します。対象は MkDocs と Pages のワークフロー、Dev Container、`compose.yml` です。
   必須のワークフローを削除する場合は、`.github/rulesets/main.json` の該当項目も
   削除します。
6. `AGENTS.md` と[設計判断](decisions.ja.md)を、自分のプロジェクトの内容に更新します。
   当てはまらないものは削除します。
7. リポジトリの設定で、private vulnerability reporting、dependency graph、Dependabot
   アラート、コードスキャンを有効にし、Pages の source を **GitHub Actions** にします。
   プライベートリポジトリで dependency review とコードスキャンを使うには、
   GitHub Advanced Security のライセンスが必要です。
8. すべてのワークフローがプルリクエストで一度成功したら、既定のブランチを保護します。
   必要な承認数を確認し（[0 にしている理由](decisions.ja.md#status-gate)）、ruleset を
   作成します。

    ```shell
    gh api --method POST repos/<owner>/<repository>/rulesets --input .github/rulesets/main.json
    ```

9. `make ci-test ci-test-docs ci-test-security ci-test-docker` を実行し、
   最初のリリースのタグを付けます。
