# ルーティング設定（Rack用シンプル版）
ROUTES = {
  'GET /health' => :health,
  'POST /optimize/knapsack/bruteforce' => :knapsack_bruteforce,
  'POST /optimize/knapsack' => :knapsack_optimization,
  'POST /optimize/shift' => :shift_optimization
}
