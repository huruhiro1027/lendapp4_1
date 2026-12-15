# 備品貸出管理アプリ（後期第4回）

備品にカテゴリを設定でき、貸出・返却の履歴をユーザーごとに記録します。

## 起動方法（授業用 Dev Container）

1. ZIPを展開し、OneDrive の外に置いた `lendapp4` フォルダを VS Code で開きます。
2. コンテナを開く前に `.env.example` を `.env` という名前でコピーします。Docker Desktopを起動し、PowerShellで次を実行します。

```powershell
Copy-Item .env.example .env
docker run --rm python:3.14-slim python -c "import secrets; print(secrets.token_urlsafe(50))"
```

表示された文字列を `.env` の `SECRET_KEY=change-me` の `change-me` と置き換えて保存します。
すでに `.env` がある場合はコピーし直さず、その設定を使用します。
VS Code のコマンドパレットから **Dev Containers: Reopen in Container** を選びます。
3. コンテナのターミナルで次を実行します。

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 0.0.0.0:8000
```

[備品一覧](http://127.0.0.1:8000/)を開き、作成したユーザーでログインします。
「カテゴリ管理」で PC、カメラ、ケーブルなどのカテゴリを登録し、「備品を登録」でカテゴリ付きの備品を作成できます。
カテゴリと貸出履歴は[管理画面](http://127.0.0.1:8000/admin/)でも確認できます。

### Windows PowerShell で SQLite を使う場合

Python 3.12 以上をインストールし、展開した `lendapp3` フォルダで実行します。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DATABASE_URL = "sqlite:///db.sqlite3"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

## 成績用課題の実装

| 難易度 | 実装した機能 | 確認方法 |
| --- | --- | --- |
| 1 | カテゴリで絞り込み | 一覧でカテゴリを選ぶと、該当する備品だけが表示される（例 `/?category=1`） |
| 1 | 期限切れを赤・太字で表示 | 返却予定日を過ぎた未返却レコードが一覧・自分の貸出・備品の履歴で強調される |
| 2 | 「自分の貸出」から返却 | `/my/` で「返却」を押すと、履歴に返却日時が残る |
| 2 | 備品ごとの貸出履歴 | 一覧の「貸出履歴」から `/<pk>/history/` を開き、貸出中・返却済みの履歴を確認できる |
| 3 | カテゴリの登録・編集・削除 | 「カテゴリ管理」で操作できる。削除したカテゴリを使っていた備品はカテゴリ未設定になる |
| 3 | 貸出期間の選択 | 3日・7日・14日から選択できる。初期値は7日 |

「自分の貸出」と備品ごとの履歴にはログインが必要です。返却できるのは借りた本人またはスタッフです。返却予定日当日は期限内です。

第2回のデータベースを引き継ぐ場合、ユーザー名と返却予定日を確認できた貸出中の備品は貸出履歴へ移行します。貸出日時は移行時刻になります。どちらかを確認できない備品は在庫ありに戻ります。

## 第4回の実装

登録・編集・削除・貸出・返却のあとに成功メッセージを表示します。メッセージは再読み込みすると消えます。
一覧では自分の貸出に「（あなた）」が付きます。他の一般ユーザーが返却を押すと赤いメッセージが出て、貸出状態は変わりません。

| API | 内容 |
| --- | --- |
| `/api/equipment/` | 全備品の件数と一覧。日本語はそのまま表示 |
| `/api/equipment/<id>/` | 指定した備品。存在しないIDは404のJSON |
| `/api/my-loans/` | 自分の貸出履歴。未ログインは403のJSON |

管理画面で一般ユーザーを2人作り、借りた本人・別ユーザー・スタッフの3通りで返却を確認できます。
返却済みの履歴も残り、自分の貸出APIの `returned` が `true` になります。
備品を辞書に変換して必要な項目と日付の文字列をJSONで返します。
自分の貸出APIでは、未ログイン時にもJSONを返すため、ログイン画面へ転送せず403を返しています。
第4回の発展課題も実装しています。

- 期限を過ぎた未返却の貸出は、一覧の上にオレンジ色の警告を表示します。返却予定日当日と返却済みの履歴は対象外です。
- `/api/equipment/?q=ノート` で備品名の部分一致検索ができます。件数も検索結果に合わせて返します。
- `/api/loans/` は貸出・返却履歴を返します。ログインが必要で、一般ユーザーは自分の履歴、スタッフは全員の履歴を確認できます。
- JSONは日本語をそのまま表示し、2文字のインデントで整形します。

コンテナ内で `python manage.py test equipment` を実行すると、操作メッセージ、返却権限、API、第3回の機能を確認できます。
