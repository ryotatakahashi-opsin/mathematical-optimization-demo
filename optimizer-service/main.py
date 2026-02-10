from flask import Flask, request, jsonify
from ortools.linear_solver import pywraplp  # Google OR-Tools: 数理最適化ライブラリ
import time

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

# 全探索版ナップサック問題（比較用）
# 数理最適化の威力を体感するための対照実験として実装
@app.route('/optimize/knapsack/bruteforce', methods=['POST'])
def knapsack_bruteforce():
    data = request.json
    items = data['items']
    capacity = data['capacity']

    start_time = time.time()

    best_value = 0
    best_combination = []
    n = len(items)

    # 全探索（2^n通り）
    # ビット演算で全パターンを生成: 0000...から1111...まで
    # アイテムが10個なら2^10 = 1024通り、20個なら約100万通り...
    for i in range(2**n):
        combination = []
        total_weight = 0
        total_value = 0

        # 各ビットがアイテムの選択/非選択を表す
        for j in range(n):
            if (i >> j) & 1:  # j番目のビットが1なら選択
                combination.append(items[j])
                total_weight += items[j]['weight']
                total_value += items[j]['value']

        # 容量制限を満たし、かつ価値が最大なら更新
        if total_weight <= capacity and total_value > best_value:
            best_value = total_value
            best_combination = combination

    elapsed_time = (time.time() - start_time) * 1000

    return jsonify({
        "method": "bruteforce",
        "status": "optimal",
        "total_value": best_value,
        "selected_items": best_combination,
        "processing_time_ms": round(elapsed_time, 2),
        "combinations_checked": 2**n
    })

# 数理最適化版ナップサック問題
# OR-Toolsを使い、効率的に最適解を求める
@app.route('/optimize/knapsack', methods=['POST'])
def optimize_knapsack():
    data = request.json
    items = data['items']
    capacity = data['capacity']

    start_time = time.time()

    # ソルバー作成
    # CBC (COIN-OR Branch and Cut): 混合整数計画法ソルバー（オープンソース）
    solver = pywraplp.Solver.CreateSolver('CBC')
    if not solver:
        return jsonify({"error": "Solver not available"}), 500

    # 【1. 決定変数の定義】
    # x[i]: アイテムiを選ぶか (0 or 1)
    # Railsで言うとモデルのカラム定義に近い概念
    x = []
    for i in range(len(items)):
        x.append(solver.IntVar(0, 1, f'x_{i}'))

    # 【2. 制約条件の定義】
    # 重さの合計が容量以下という「ビジネスルール」を数式で表現
    # Railsのバリデーションのような役割
    constraint = solver.Constraint(0, capacity)
    for i, item in enumerate(items):
        constraint.SetCoefficient(x[i], item['weight'])

    # 【3. 目的関数の定義】
    # 価値の合計を最大化 = 「何を最適化したいか」を明示
    objective = solver.Objective()
    for i, item in enumerate(items):
        objective.SetCoefficient(x[i], item['value'])
    objective.SetMaximization()

    # 【4. 求解】
    # ソルバーが自動的に最適解を探索（全探索と違い賢く探す）
    status = solver.Solve()

    elapsed_time = (time.time() - start_time) * 1000

    # 求解結果の確認
    if status == pywraplp.Solver.OPTIMAL:
        result = {
            "method": "mathematical_optimization",
            "status": "optimal",
            "total_value": int(objective.Value()),
            "selected_items": [],
            "processing_time_ms": round(elapsed_time, 2)
        }

        # 各アイテムの決定変数の値を確認
        # solution_value()が1に近ければ選択、0に近ければ非選択
        for i, item in enumerate(items):
            if x[i].solution_value() > 0.5:  # 浮動小数点の誤差を考慮して0.5で判定
                result["selected_items"].append({
                    "name": item['name'],
                    "value": item['value'],
                    "weight": item['weight']
                })

        return jsonify(result)
    else:
        # 制約が厳しすぎて解が見つからない場合（実務では制約の見直しが必要）
        return jsonify({"status": "no_solution"}), 400

# シフト最適化
# より実務に近い問題：複数の制約を同時に満たす組み合わせを探す
@app.route('/optimize/shift', methods=['POST'])
def optimize_shift():
    data = request.json
    staff = data['staff']          # スタッフの名前リスト
    days = data['days']            # 曜日リスト
    required_staff = data['required_staff']      # 各日の必要人数
    day_off_requests = data['day_off_requests']  # 各スタッフの希望休

    start_time = time.time()

    solver = pywraplp.Solver.CreateSolver('CBC')
    if not solver:
        return jsonify({"error": "Solver not available"}), 500

    # 【1. 決定変数の定義】
    # shifts[スタッフ名][曜日]: そのスタッフがその日に勤務するか (0 or 1)
    # Railsで言うと Shift.find_by(staff: s, day: d).working のようなイメージ
    shifts = {}
    for s in staff:
        shifts[s] = {}
        for d in days:
            shifts[s][d] = solver.IntVar(0, 1, f'shift_{s}_{d}')

    # 【2. 制約条件の定義】
    # ビジネスルールを数式で表現（制約が増えてもコードの構造は崩れない）

    # 制約1: 各日の必要人数を満たす
    # 例）月曜は2人必要 → 全スタッフの月曜の勤務の合計 = 2
    for d in days:
        constraint = solver.Constraint(required_staff[d], required_staff[d])
        for s in staff:
            constraint.SetCoefficient(shifts[s][d], 1)

    # 制約2: 各スタッフの週の勤務日数は2〜4日
    # 労働基準法や就業規則に基づく制約
    for s in staff:
        constraint = solver.Constraint(2, 4)
        for d in days:
            constraint.SetCoefficient(shifts[s][d], 1)

    # 【3. 目的関数の定義】
    # 希望休を考慮した満足度を最大化
    # 希望休の日に勤務させるとペナルティ（-10点）
    # → ペナルティを最小化 = 満足度を最大化
    objective = solver.Objective()
    for s in staff:
        for d in days:
            penalty = day_off_requests[s][d] * 10
            objective.SetCoefficient(shifts[s][d], -penalty)
    objective.SetMaximization()

    # 【4. 求解】
    # すべての制約を満たしつつ、目的関数を最大化する組み合わせを自動で探索
    status = solver.Solve()

    elapsed_time = (time.time() - start_time) * 1000

    if status == pywraplp.Solver.OPTIMAL:
        # 最適解からシフト表を構築
        schedule = {}
        for s in staff:
            schedule[s] = {}
            for d in days:
                schedule[s][d] = int(shifts[s][d].solution_value())

        # 希望休が通った数を計算（KPI測定用）
        # スタッフの満足度を可視化
        day_off_granted = {}
        for s in staff:
            granted = 0
            for d in days:
                # 希望休を出していて、実際に休みになっている場合
                if day_off_requests[s][d] == 1 and shifts[s][d].solution_value() < 0.5:
                    granted += 1
            day_off_granted[s] = granted

        return jsonify({
            "status": "optimal",
            "schedule": schedule,
            "day_off_granted": day_off_granted,
            "processing_time_ms": round(elapsed_time, 2)
        })
    else:
        # 解が見つからない場合
        # 例）必要人数が多すぎる、制約が矛盾している等
        return jsonify({"status": "no_solution"}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
