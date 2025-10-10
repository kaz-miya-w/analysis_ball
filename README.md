# Baseball Analytics System

プロ野球ドラフト成功率分析システム - ドラフト指名データと選手成績を分析・可視化するWebアプリケーション

## 概要

このシステムは、プロ野球のドラフト指名データと選手の現役成績データを収集・分析し、ドラフトの成功率を様々な観点から可視化するWebアプリケーションです。

## 機能

- ドラフト指名データの収集と管理
- 選手成績データ（投手・打者）の収集
- ドラフト成功率の分析
- インタラクティブなデータ可視化
- Webベースのユーザーインターフェース

## セットアップ

### 前提条件

- Python 3.8以上
- pip (Python package installer)

### インストール

1. リポジトリをクローン
```bash
git clone <repository-url>
cd baseball-analytics
```

2. セットアップスクリプトを実行
```bash
python setup.py
```

このスクリプトは以下を自動実行します：
- Python仮想環境の作成
- 必要なライブラリのインストール
- 環境設定ファイルの作成
- データベースの初期化

### 手動セットアップ（オプション）

1. 仮想環境の作成と有効化
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

2. 依存関係のインストール
```bash
pip install -r requirements.txt
```

3. 環境設定
```bash
cp .env.example .env
# .envファイルを編集して適切な値を設定
```

4. データベース初期化
```bash
python database.py
```

## 使用方法

### アプリケーションの起動

```bash
# 仮想環境を有効化
source venv/bin/activate  # macOS/Linux
# または
venv\Scripts\activate     # Windows

# アプリケーション起動
python app.py
```

ブラウザで `http://localhost:5000` にアクセス

### テストの実行

```bash
# 全テストを実行
pytest

# カバレッジ付きでテスト実行
pytest --cov=.

# 特定のテストファイルを実行
pytest tests/test_database.py
```

## プロジェクト構造

```
baseball-analytics/
├── app.py                 # メインアプリケーション
├── config.py             # 設定管理
├── database.py           # データベース初期化
├── models.py             # SQLAlchemy ORM モデル
├── requirements.txt      # Python依存関係
├── setup.py             # セットアップスクリプト
├── .env.example         # 環境変数テンプレート
├── data_collector/      # データ収集モジュール
├── analytics/           # 分析エンジン
├── visualization/       # 可視化モジュール
├── web_app/            # Webアプリケーション
└── tests/              # テストファイル
```

## 開発

### 新機能の追加

1. 適切なモジュールディレクトリに実装
2. 対応するテストを作成
3. ドキュメントを更新

### データベーススキーマの変更

1. `models.py`でモデルを更新
2. `database.py`でマイグレーション処理を追加
3. テストを更新

## ライセンス

MIT License