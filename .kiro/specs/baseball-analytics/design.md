# 設計文書

## 概要

プロ野球ドラフト成功率分析システムは、ドラフト指名データと選手の現役成績データを収集・分析し、ドラフトの成功率を様々な観点から可視化するWebアプリケーションです。投手・打者別の年別詳細データを蓄積し、指名順位や球団別の成功パターンを分析します。

## アーキテクチャ

### システム全体構成

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   フロントエンド   │    │   バックエンド    │    │   データ層      │
│                │    │                │    │                │
│ - HTML/CSS/JS  │◄──►│ - Flask API     │◄──►│ - SQLite/      │
│ - Bootstrap    │    │ - データ処理     │    │   PostgreSQL   │
│ - Plotly.js    │    │ - 分析エンジン   │    │ - ファイル      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                    ┌─────────────────┐
                    │  外部データ源    │
                    │                │
                    │ - 公式サイト     │
                    │ - API          │
                    │ - CSV ファイル   │
                    └─────────────────┘
```

### レイヤー構成

1. **プレゼンテーション層**: Webインターフェース
2. **アプリケーション層**: ビジネスロジック・分析処理
3. **データアクセス層**: データベース操作・外部データ取得
4. **データ層**: データ永続化

## コンポーネントとインターフェース

### 1. データ収集モジュール (data_collector)

**責任**: ドラフト情報と選手成績データの取得・前処理

**主要クラス**:
- `DraftDataCollector`: ドラフト指名データ収集
- `PlayerStatsCollector`: 選手成績データ収集
- `PitcherStatsCollector`: 投手成績専用収集
- `BatterStatsCollector`: 打者成績専用収集
- `DataValidator`: データ検証・クリーニング

**インターフェース**:
```python
class DraftDataCollector:
    def collect_draft_data(self, year: int) -> pd.DataFrame
    def get_draft_picks_by_year(self, start_year: int, end_year: int) -> pd.DataFrame
    def validate_draft_data(self, data: pd.DataFrame) -> bool

class PlayerStatsCollector:
    def collect_career_stats(self, player_id: str) -> pd.DataFrame
    def collect_yearly_stats(self, player_id: str, year: int) -> dict
    def get_pitcher_stats(self, player_id: str) -> pd.DataFrame
    def get_batter_stats(self, player_id: str) -> pd.DataFrame
```

### 2. データ分析モジュール (analytics)

**責任**: ドラフト成功率分析・選手成績評価

**主要クラス**:
- `DraftSuccessAnalyzer`: ドラフト成功率分析
- `PlayerCareerAnalyzer`: 選手キャリア分析
- `TeamDraftAnalyzer`: 球団別ドラフト分析
- `PositionAnalyzer`: ポジション別成功率分析

**インターフェース**:
```python
class DraftSuccessAnalyzer:
    def calculate_success_rate_by_round(self, year: int) -> pd.DataFrame
    def analyze_team_draft_performance(self, team: str, years: list) -> dict
    def compare_draft_classes(self, years: list) -> pd.DataFrame
    def evaluate_player_success(self, player_id: str) -> dict

class PlayerCareerAnalyzer:
    def calculate_career_war(self, player_id: str) -> float
    def get_peak_performance_years(self, player_id: str) -> list
    def analyze_career_trajectory(self, player_id: str) -> dict
```

### 3. 可視化モジュール (visualization)

**責任**: グラフ・チャート生成

**主要クラス**:
- `ChartGenerator`: 基本グラフ生成
- `InteractiveChart`: インタラクティブグラフ
- `DashboardBuilder`: ダッシュボード構築

**インターフェース**:
```python
class ChartGenerator:
    def create_line_chart(self, data: pd.DataFrame, config: dict) -> str
    def create_bar_chart(self, data: pd.DataFrame, config: dict) -> str
    def create_scatter_plot(self, data: pd.DataFrame, config: dict) -> str
```

### 4. Webアプリケーション (web_app)

**責任**: HTTP リクエスト処理・UI提供

**主要コンポーネント**:
- `app.py`: Flaskアプリケーション
- `routes/`: ルーティング定義
- `templates/`: HTMLテンプレート
- `static/`: CSS/JavaScript

## データモデル

### 1. ドラフト指名データ (DraftPick)

```python
class DraftPick:
    id: str              # 指名ID
    year: int            # ドラフト年
    round: int           # 指名順位（巡目）
    pick_number: int     # 全体指名順位
    player_name: str     # 選手名
    team: str            # 指名球団
    position: str        # ポジション
    high_school: str     # 出身高校
    university: str      # 出身大学
    draft_type: str      # ドラフト種別（高校生/大学生/社会人）
```

### 2. 選手基本データ (Player)

```python
class Player:
    id: str              # 選手ID
    name: str            # 選手名
    draft_pick_id: str   # ドラフト指名ID（外部キー）
    birth_date: date     # 生年月日
    debut_date: date     # プロデビュー日
    retirement_date: date # 引退日
    primary_position: str # 主要ポジション
    throws: str          # 投打（右投/左投）
    bats: str            # 打席（右打/左打/両打）
```

### 3. 投手年別成績 (PitcherStats)

```python
class PitcherStats:
    id: str              # 成績ID
    player_id: str       # 選手ID
    year: int            # 年度
    team: str            # 所属チーム
    games: int           # 登板数
    wins: int            # 勝利数
    losses: int          # 敗戦数
    saves: int           # セーブ数
    innings_pitched: float # 投球回
    earned_runs: int     # 自責点
    era: float           # 防御率
    strikeouts: int      # 奪三振
    walks: int           # 与四球
    whip: float          # WHIP
    war: float           # WAR
```

### 4. 打者年別成績 (BatterStats)

```python
class BatterStats:
    id: str              # 成績ID
    player_id: str       # 選手ID
    year: int            # 年度
    team: str            # 所属チーム
    games: int           # 出場試合数
    at_bats: int         # 打数
    hits: int            # 安打数
    doubles: int         # 二塁打
    triples: int         # 三塁打
    home_runs: int       # 本塁打
    rbis: int            # 打点
    runs: int            # 得点
    stolen_bases: int    # 盗塁
    batting_average: float # 打率
    on_base_percentage: float # 出塁率
    slugging_percentage: float # 長打率
    ops: float           # OPS
    war: float           # WAR
```

### 5. データベーススキーマ

```sql
-- ドラフト指名テーブル
CREATE TABLE draft_picks (
    id VARCHAR(50) PRIMARY KEY,
    year INTEGER NOT NULL,
    round INTEGER NOT NULL,
    pick_number INTEGER,
    player_name VARCHAR(100) NOT NULL,
    team VARCHAR(50) NOT NULL,
    position VARCHAR(20),
    high_school VARCHAR(100),
    university VARCHAR(100),
    draft_type VARCHAR(20)
);

-- 選手基本情報テーブル
CREATE TABLE players (
    id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    draft_pick_id VARCHAR(50) REFERENCES draft_picks(id),
    birth_date DATE,
    debut_date DATE,
    retirement_date DATE,
    primary_position VARCHAR(20),
    throws VARCHAR(10),
    bats VARCHAR(10)
);

-- 投手年別成績テーブル
CREATE TABLE pitcher_stats (
    id VARCHAR(50) PRIMARY KEY,
    player_id VARCHAR(50) REFERENCES players(id),
    year INTEGER NOT NULL,
    team VARCHAR(50),
    games INTEGER,
    wins INTEGER,
    losses INTEGER,
    saves INTEGER,
    innings_pitched DECIMAL(5,1),
    earned_runs INTEGER,
    era DECIMAL(4,2),
    strikeouts INTEGER,
    walks INTEGER,
    whip DECIMAL(4,2),
    war DECIMAL(4,1)
);

-- 打者年別成績テーブル
CREATE TABLE batter_stats (
    id VARCHAR(50) PRIMARY KEY,
    player_id VARCHAR(50) REFERENCES players(id),
    year INTEGER NOT NULL,
    team VARCHAR(50),
    games INTEGER,
    at_bats INTEGER,
    hits INTEGER,
    doubles INTEGER,
    triples INTEGER,
    home_runs INTEGER,
    rbis INTEGER,
    runs INTEGER,
    stolen_bases INTEGER,
    batting_average DECIMAL(4,3),
    on_base_percentage DECIMAL(4,3),
    slugging_percentage DECIMAL(4,3),
    ops DECIMAL(4,3),
    war DECIMAL(4,1)
);
```

## エラーハンドリング

### 1. データ収集エラー

- **ネットワークエラー**: リトライ機構・代替データソース
- **データ形式エラー**: バリデーション・データクリーニング
- **レート制限**: 適切な間隔での再試行

### 2. 分析処理エラー

- **データ不足**: 警告表示・代替分析手法
- **計算エラー**: 例外処理・エラーログ記録
- **メモリ不足**: データサンプリング・バッチ処理

### 3. Webアプリケーションエラー

- **404エラー**: カスタムエラーページ
- **500エラー**: ログ記録・管理者通知
- **セッションエラー**: 自動再ログイン・データ復旧

## テスト戦略

### 1. 単体テスト

- **データ収集**: モックデータでの検証
- **分析ロジック**: 既知データでの結果検証
- **可視化**: グラフ生成の正常性確認

### 2. 統合テスト

- **API エンドポイント**: リクエスト・レスポンス検証
- **データフロー**: 収集→分析→可視化の一連処理
- **データベース**: CRUD操作の整合性確認

### 3. E2Eテスト

- **ユーザーシナリオ**: 実際の操作フローの自動化
- **パフォーマンス**: 大量データでの応答時間測定
- **ブラウザ互換性**: 主要ブラウザでの動作確認

### 4. テストツール

- **pytest**: 単体・統合テスト
- **Selenium**: E2Eテスト
- **pytest-cov**: カバレッジ測定
- **locust**: 負荷テスト