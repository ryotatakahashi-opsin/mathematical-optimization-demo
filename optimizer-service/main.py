from flask import Flask, request, jsonify
from ortools.linear_solver import pywraplp
import time

app = Flask(__name__)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

# 全探索版ナップサック問題（比較用）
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
    for i in range(2**n):
        combination = []
        total_weight = 0
        total_value = 0

        for j in range(n):
            if (i >> j) & 1:
                combination.append(items[j])
                total_weight += items[j]['weight']
                total_value += items[j]['value']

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
@app.route('/optimize/knapsack', methods=['POST'])
def optimize_knapsack():
    data = request.json
    items = data['items']
    capacity = data['capacity']

    start_time = time.time()

    # ソルバー作成
    solver = pywraplp.Solver.CreateSolver('CBC')
    if not solver:
        return jsonify({"error": "Solver not available"}), 500

    # 決定変数
    x = []
    for i in range(len(items)):
        x.append(solver.IntVar(0, 1, f'x_{i}'))

    # 制約条件：重さの合計が容量以下
    constraint = solver.Constraint(0, capacity)
    for i, item in enumerate(items):
        constraint.SetCoefficient(x[i], item['weight'])

    # 目的関数：価値の合計を最大化
    objective = solver.Objective()
    for i, item in enumerate(items):
        objective.SetCoefficient(x[i], item['value'])
    objective.SetMaximization()

    # 求解
    status = solver.Solve()

    elapsed_time = (time.time() - start_time) * 1000

    if status == pywraplp.Solver.OPTIMAL:
        result = {
            "method": "mathematical_optimization",
            "status": "optimal",
            "total_value": int(objective.Value()),
            "selected_items": [],
            "processing_time_ms": round(elapsed_time, 2)
        }

        for i, item in enumerate(items):
            if x[i].solution_value() > 0.5:
                result["selected_items"].append({
                    "name": item['name'],
                    "value": item['value'],
                    "weight": item['weight']
                })

        return jsonify(result)
    else:
        return jsonify({"status": "no_solution"}), 400

# シフト最適化
@app.route('/optimize/shift', methods=['POST'])
def optimize_shift():
    data = request.json
    staff = data['staff']
    days = data['days']
    required_staff = data['required_staff']
    day_off_requests = data['day_off_requests']

    start_time = time.time()

    solver = pywraplp.Solver.CreateSolver('CBC')
    if not solver:
        return jsonify({"error": "Solver not available"}), 500

    # 決定変数：shifts[s][d] = スタッフsが日dに勤務するか
    shifts = {}
    for s in staff:
        shifts[s] = {}
        for d in days:
            shifts[s][d] = solver.IntVar(0, 1, f'shift_{s}_{d}')

    # 制約1: 各日の必要人数を満たす
    for d in days:
        constraint = solver.Constraint(required_staff[d], required_staff[d])
        for s in staff:
            constraint.SetCoefficient(shifts[s][d], 1)

    # 制約2: 各スタッフの週の勤務日数は2〜4日
    for s in staff:
        constraint = solver.Constraint(2, 4)
        for d in days:
            constraint.SetCoefficient(shifts[s][d], 1)

    # 目的関数: 希望休を考慮した満足度を最大化
    objective = solver.Objective()
    for s in staff:
        for d in days:
            penalty = day_off_requests[s][d] * 10
            objective.SetCoefficient(shifts[s][d], -penalty)
    objective.SetMaximization()

    # 求解
    status = solver.Solve()

    elapsed_time = (time.time() - start_time) * 1000

    if status == pywraplp.Solver.OPTIMAL:
        schedule = {}
        for s in staff:
            schedule[s] = {}
            for d in days:
                schedule[s][d] = int(shifts[s][d].solution_value())

        # 希望休が通った数を計算
        day_off_granted = {}
        for s in staff:
            granted = 0
            for d in days:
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
        return jsonify({"status": "no_solution"}), 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=True)
