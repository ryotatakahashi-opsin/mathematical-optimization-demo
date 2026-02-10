require_relative '../../config/application'

class ApplicationController
  # Python最適化サービスのURL（Docker Compose環境ではサービス名で名前解決される）
  OPTIMIZER_SERVICE_URL = ENV.fetch('OPTIMIZER_SERVICE_URL', 'http://optimizer-service:8000')
  VIEWS_DIR = File.expand_path('../../app/views', __dir__)

  def self.call(env)
    new.call(env)
  end

  def call(env)
    request = Rack::Request.new(env)
    route_key = "#{request.request_method} #{request.path}"

    case route_key
    when 'GET /'                              then render_page('数理最適化デモ', 'index')
    when 'GET /knapsack'                      then render_page('ナップサック問題', 'knapsack')
    when 'GET /shift'                         then render_page('シフト最適化', 'shift')
    when 'GET /health'                        then health
    when 'POST /optimize/knapsack/bruteforce' then proxy_knapsack(request, '/optimize/knapsack/bruteforce')
    when 'POST /optimize/knapsack'            then proxy_knapsack(request, '/optimize/knapsack')
    when 'POST /optimize/shift'               then proxy_shift(request)
    else not_found
    end
  end

  private

  # ---- HTML Rendering ----

  def render_page(title, view_name)
    layout_css = File.read(File.join(VIEWS_DIR, 'layout.html'))
    body = File.read(File.join(VIEWS_DIR, "#{view_name}.html"))

    html = <<~HTML
      <!DOCTYPE html>
      <html lang="ja">
      <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>#{title}</title>
        #{layout_css}
      </head>
      <body>
        #{body}
        <div class="footer">数理最適化デモ — Rails + Python(OR-Tools)</div>
      </body>
      </html>
    HTML

    html_response(html)
  end

  # ---- API Endpoints ----

  def health
    json_response({ status: 'ok', service: 'rails-app' })
  end

  # ナップサック問題のプロキシメソッド
  # Railsはフロントエンドとルーティングに専念し、重い計算はPythonサービスに委譲
  # マイクロサービスアーキテクチャの典型的なパターン
  def proxy_knapsack(request, path)
    # リクエストボディからJSONを読み取り
    body = read_json_body(request)

    # フロントエンドからデータが来ればそれを使い、なければデフォルトデータを使用
    payload = if body && body['items']
      body
    else
      { items: default_items, capacity: 50 }
    end

    # HTTPartyでPython最適化サービスにPOSTリクエスト
    # Railsの感覚で言えば外部APIを叩く処理（Faraday, Net::HTTPの代わりにHTTPartyを使用）
    response = HTTParty.post(
      "#{OPTIMIZER_SERVICE_URL}#{path}",  # 例: http://optimizer-service:8000/optimize/knapsack
      headers: { 'Content-Type' => 'application/json' },
      body: payload.to_json,
      timeout: 300  # 最適化計算は時間がかかる可能性があるので長めのタイムアウト
    )

    # Pythonからのレスポンスをそのままクライアントに返す（プロキシとして機能）
    json_response(response.parsed_response)
  end

  # シフト最適化のプロキシメソッド
  # より実務的な例：複雑な制約条件を持つスケジューリング問題
  def proxy_shift(request)
    # デモ用のシフトデータ（実務では User.all や Shift.where(...) から取得）
    staff = ['田中', '鈴木', '佐藤', '高橋', '渡辺']
    days = ['月', '火', '水', '木', '金']
    required_staff = { '月' => 2, '火' => 3, '水' => 2, '木' => 3, '金' => 2 }

    # 各スタッフの希望休（1=休み希望、0=希望なし）
    # 実務では DayOffRequest.where(staff: staff).to_h のようなデータ取得
    day_off_requests = {
      '田中' => { '月' => 0, '火' => 0, '水' => 1, '木' => 0, '金' => 0 },
      '鈴木' => { '月' => 0, '火' => 1, '水' => 0, '木' => 0, '金' => 1 },
      '佐藤' => { '月' => 1, '火' => 0, '水' => 0, '木' => 0, '金' => 0 },
      '高橋' => { '月' => 0, '火' => 0, '水' => 0, '木' => 1, '金' => 0 },
      '渡辺' => { '月' => 0, '火' => 0, '水' => 0, '木' => 0, '金' => 1 }
    }

    # Python最適化サービスにPOST
    # Railsで複雑なロジックを書く代わりに、計算エンジンに委譲することで
    # コードの責務を分離し、保守性を向上
    response = HTTParty.post(
      "#{OPTIMIZER_SERVICE_URL}/optimize/shift",
      headers: { 'Content-Type' => 'application/json' },
      body: { staff: staff, days: days, required_staff: required_staff, day_off_requests: day_off_requests }.to_json
    )

    # Pythonから返ってきた最適化結果をそのままクライアントに返す
    # レスポンス例: { status: "optimal", schedule: {...}, day_off_granted: {...}, processing_time_ms: 15.42 }
    json_response(response.parsed_response)
  end

  # ---- Helpers ----

  # デモ用のナップサックアイテムデータ
  # 実務では Product.all や Item.where(...) のようなデータ取得
  def default_items
    [
      { name: 'アイテムA', value: 60, weight: 10 },
      { name: 'アイテムB', value: 100, weight: 20 },
      { name: 'アイテムC', value: 120, weight: 30 },
      { name: 'アイテムD', value: 80, weight: 15 },
      { name: 'アイテムE', value: 90, weight: 25 },
      { name: 'アイテムF', value: 70, weight: 12 },
      { name: 'アイテムG', value: 110, weight: 28 },
      { name: 'アイテムH', value: 50, weight: 8 },
      { name: 'アイテムI', value: 95, weight: 22 },
      { name: 'アイテムJ', value: 85, weight: 18 }
    ]
  end

  # リクエストボディからJSONを安全に読み取るヘルパー
  # パースエラー時はnilを返す
  def read_json_body(request)
    body = request.body.read
    return nil if body.nil? || body.empty?
    JSON.parse(body)
  rescue JSON::ParserError
    nil
  end

  def not_found
    json_response({ error: 'Not Found' }, 404)
  end

  def json_response(data, status = 200)
    [status, { 'content-type' => 'application/json' }, [data.to_json]]
  end

  def html_response(html, status = 200)
    [status, { 'content-type' => 'text/html; charset=utf-8' }, [html]]
  end
end
