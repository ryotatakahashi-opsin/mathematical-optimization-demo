# 数理最適化デモアプリケーション

Rails + Python(OR-Tools)を使った数理最適化のデモアプリケーションです。全探索との比較や実用的なシフト最適化を体験できます。

## 📋 概要

このプロジェクトでは、以下の3つのデモを実行できます：

1. **全探索版ナップサック問題**（Python） - 2^n通りの組み合わせを試す素朴な実装
2. **数理最適化版ナップサック問題**（Python + OR-Tools） - 効率的な最適化アルゴリズム
3. **シフト最適化**（Python + OR-Tools） - 実務的なスケジューリング問題

## 🏗️ アーキテクチャ

```
┌─────────────┐      HTTP      ┌────────────────────┐
│             │ ────────────▶   │                    │
│  Rails App  │                 │ Optimizer Service  │
│  (port 3000)│ ◀────────────   │    (Python)        │
│             │      JSON       │    (port 8000)     │
└─────────────┘                 └────────────────────┘
```

- **Rails App**: フロントエンドとAPIゲートウェイ（Rack使用）
- **Optimizer Service**: 最適化エンジン（Flask + OR-Tools）

## 🚀 クイックスタート

### 前提条件

- Docker
- Docker Compose

### 起動方法

```bash
# ビルドと起動
docker-compose up --build

# または別々に実行
docker-compose build
docker-compose up
```

起動後、以下のURLにアクセス：
- Web UI: http://localhost:3000
- Optimizer Service: http://localhost:8000

## 📁 プロジェクト構成

```
mathematical-optimization-demo/
├── docker-compose.yml          # サービス構成定義
├── optimizer-service/          # Python最適化サービス
│   ├── Dockerfile
│   ├── requirements.txt
│   └── main.py                 # Flask API + OR-Tools実装
├── rails-app/                  # Railsアプリケーション
│   ├── Dockerfile
│   ├── Gemfile
│   ├── config.ru               # Rackエントリポイント
│   ├── config/
│   │   ├── application.rb
│   │   ├── boot.rb
│   │   └── routes.rb
│   └── app/
│       ├── controllers/
│       │   └── application_controller.rb
│       └── views/              # HTMLテンプレート
│           ├── layout.html
│           ├── index.html
│           ├── knapsack.html
│           └── shift.html
└── docs/                       # ドキュメント
```

## 🔧 API仕様

### ヘルスチェック

```bash
# Optimizer Service
curl http://localhost:8000/health

# Rails App
curl http://localhost:3000/health
```

### ナップサック問題（全探索版）

```bash
curl -X POST http://localhost:3000/optimize/knapsack/bruteforce \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"name": "アイテムA", "value": 60, "weight": 10},
      {"name": "アイテムB", "value": 100, "weight": 20}
    ],
    "capacity": 50
  }'
```

**レスポンス例:**
```json
{
  "method": "bruteforce",
  "status": "optimal",
  "total_value": 375,
  "selected_items": [...],
  "processing_time_ms": 1.23,
  "combinations_checked": 1024
}
```

### ナップサック問題（数理最適化版）

```bash
curl -X POST http://localhost:3000/optimize/knapsack \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"name": "アイテムA", "value": 60, "weight": 10},
      {"name": "アイテムB", "value": 100, "weight": 20}
    ],
    "capacity": 50
  }'
```

**レスポンス例:**
```json
{
  "method": "mathematical_optimization",
  "status": "optimal",
  "total_value": 375,
  "selected_items": [...],
  "processing_time_ms": 0.52
}
```

### シフト最適化

```bash
curl -X POST http://localhost:3000/optimize/shift
```

**レスポンス例:**
```json
{
  "status": "optimal",
  "schedule": {
    "田中": {"月": 1, "火": 0, "水": 0, "木": 1, "金": 1},
    "鈴木": {"月": 0, "火": 1, "水": 1, "木": 0, "金": 0}
  },
  "day_off_granted": {
    "田中": 1,
    "鈴木": 2
  },
  "processing_time_ms": 15.42
}
```

## 🎯 デモの見どころ

### 1. 計算時間の比較
- **全探索**: アイテム数nに対してO(2^n) - 指数的に増加
- **数理最適化**: 効率的なアルゴリズムで高速に解決

### 2. 制約条件の扱い
シフト最適化では以下の制約を同時に満たす：
- 各日の必要人数を確保
- スタッフの勤務日数制限（週2〜4日）
- 希望休の考慮（できる限り希望を通す）

### 3. スケーラビリティ
アイテム数を増やした場合の処理時間の違いを体験できます。

## 🛠️ 開発

### ローカル開発環境

```bash
# ログをリアルタイムで確認
docker-compose up

# バックグラウンドで起動
docker-compose up -d

# ログを確認
docker-compose logs -f

# 特定のサービスのログのみ
docker-compose logs -f optimizer-service
```

### コンテナに入る

```bash
# Railsアプリ
docker-compose exec rails-app bash

# Optimizerサービス
docker-compose exec optimizer-service bash
```

### 依存関係の更新

**Rails (Ruby):**
```bash
# Gemfile編集後
docker-compose run --rm rails-app bundle install
docker-compose up --build rails-app
```

**Python:**
```bash
# requirements.txt編集後
docker-compose up --build optimizer-service
```

## 🐛 トラブルシューティング

### ポート競合エラー

```yaml
# docker-compose.ymlのポート番号を変更
services:
  rails-app:
    ports:
      - "3001:3000"  # 3000が使用中の場合
```

### Optimizerサービスに接続できない

```bash
# サービスの状態確認
docker-compose ps

# ヘルスチェック確認
docker-compose logs optimizer-service | grep health

# 再起動
docker-compose restart optimizer-service
```

### イメージのクリーンビルド

```bash
# キャッシュを使わずビルド
docker-compose build --no-cache

# コンテナとイメージを削除して再構築
docker-compose down --rmi all
docker-compose up --build
```

## 📚 使用技術

### バックエンド
- **Ruby**: 3.2
- **Rack**: 3.0 - 軽量なWebサーバーインターフェース
- **HTTParty**: HTTP通信
- **Python**: 3.11
- **Flask**: 3.0 - Webフレームワーク
- **OR-Tools**: 9.8 - Googleの最適化ライブラリ

### インフラ
- **Docker** - コンテナ化
- **Docker Compose** - マルチコンテナ管理

### アルゴリズム
- **CBC Solver** (Coin-or Branch and Cut) - 混合整数計画法ソルバー

## 🧪 テスト用データ

デフォルトで以下のテストデータが用意されています：

**ナップサック問題:**
- アイテム数: 10個
- 容量制限: 50kg
- 各アイテムに価値と重さが設定

**シフト最適化:**
- スタッフ: 5名
- 期間: 平日5日間
- 各日の必要人数: 2〜3名
- 各スタッフの希望休: あり

## 📖 参考資料

- [Google OR-Tools公式ドキュメント](https://developers.google.com/optimization)
- [ナップサック問題 - Wikipedia](https://ja.wikipedia.org/wiki/%E3%83%8A%E3%83%83%E3%83%97%E3%82%B5%E3%83%83%E3%82%AF%E5%95%8F%E9%A1%8C)
- [混合整数計画法 - Wikipedia](https://ja.wikipedia.org/wiki/%E6%B7%B7%E5%90%88%E6%95%B4%E6%95%B0%E8%A8%88%E7%94%BB%E5%95%8F%E9%A1%8C)

## 📝 ライセンス

このプロジェクトはデモ・教育目的で作成されています。

## 🤝 コントリビューション

バグ報告や機能リクエストは Issue でお願いします。
