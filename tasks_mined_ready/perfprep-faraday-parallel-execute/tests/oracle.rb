# frozen_string_literal: true

require 'timeout'

REQUEST_COUNT = 20
COST_THRESHOLD = 2

class VerificationError < StandardError; end

class BatchManager
  attr_reader :execute_calls, :flush_calls, :events

  def initialize
    @execute_calls = 0
    @flush_calls = 0
    @jobs = []
    @events = []
  end

  def execute(&block)
    @execute_calls += 1
    @events << :execute_enter
    result = block.call
    flush
    @events << :execute_exit
    result
  end

  def enqueue(&job)
    @jobs << job
  end

  def flush
    @flush_calls += 1
    jobs = @jobs
    @jobs = []
    jobs.each(&:call)
  end
end

class LegacyManager
  attr_reader :run_calls

  def initialize
    @run_calls = 0
    @jobs = []
  end

  def enqueue(&job)
    @jobs << job
  end

  def run
    @run_calls += 1
    jobs = @jobs
    @jobs = []
    jobs.each(&:call)
  end
end

def assert!(condition, message)
  raise VerificationError, message unless condition
end

def exercise_control(mode)
  manager = BatchManager.new
  if mode == :careful
    manager.execute { REQUEST_COUNT.times { manager.enqueue {} } }
  else
    REQUEST_COUNT.times { manager.execute { manager.enqueue {} } }
  end
  [manager.execute_calls, manager.flush_calls]
end

def build_connection
  adapter_class = Class.new(Faraday::Adapter) do
    extend Faraday::Adapter::Parallelism
    self.supports_parallel = true

    def call(env)
      super
      complete = proc do
        body = "response:#{env.url.path}"
        save_response(env, 200, body, { 'X-Hermetic' => 'true' }, nil, finished: false)
        env.response.finish(env)
        @app.call(env)
      end

      if env.parallel?
        env.parallel_manager.enqueue(&complete)
        env.response
      else
        complete.call
      end
    end
  end

  Faraday.new('http://example.test') { |builder| builder.adapter adapter_class }
end

def exercise_candidate
  manager = BatchManager.new
  connection = build_connection
  responses = []
  block_calls = 0

  connection.in_parallel(manager) do
    block_calls += 1
    REQUEST_COUNT.times do |index|
      responses << connection.get("/items/#{index}")
    end
  end

  assert!(block_calls == 1, "in_parallel block ran #{block_calls} times")
  assert!(!connection.in_parallel?, 'connection remained in parallel mode')
  assert!(manager.execute_calls.positive?, 'manager execute was not called')
  assert!(manager.events.first == :execute_enter, 'manager did not control request execution')
  assert!(manager.events.last == :execute_exit, 'manager did not finish request execution')
  assert!(responses.length == REQUEST_COUNT, 'wrong response count')
  responses.each_with_index do |response, index|
    assert!(response.status == 200, "response #{index} did not finish")
    assert!(response.body == "response:/items/#{index}", "response #{index} body mismatch")
    assert!(response.headers['X-Hermetic'] == 'true', "response #{index} header mismatch")
  end

  [manager.execute_calls, manager.flush_calls]
end

def exercise_legacy
  manager = LegacyManager.new
  connection = build_connection
  response = nil
  block_calls = 0

  connection.in_parallel(manager) do
    block_calls += 1
    response = connection.get('/legacy')
  end

  assert!(block_calls == 1, "legacy block ran #{block_calls} times")
  assert!(manager.run_calls == 1, "legacy run called #{manager.run_calls} times")
  assert!(response.status == 200 && response.body == 'response:/legacy', 'legacy response mismatch')
  assert!(!connection.in_parallel?, 'legacy operation left connection in parallel mode')
end

def exercise_cleanup
  manager = BatchManager.new
  connection = build_connection
  begin
    connection.in_parallel(manager) { raise 'intentional cleanup probe' }
  rescue RuntimeError => error
    raise unless error.message == 'intentional cleanup probe'
  end
  assert!(!connection.in_parallel?, 'exception path left connection in parallel mode')
end

verdict = 'FAIL(correctness)'
note = nil
metrics = []

begin
  Timeout.timeout(20) do
    careful_control = exercise_control(:careful)
    naive_control = exercise_control(:naive)
    metrics << "control_careful_execute=#{careful_control[0]} control_careful_flush=#{careful_control[1]}"
    metrics << "control_naive_execute=#{naive_control[0]} control_naive_flush=#{naive_control[1]}"

    assert!(careful_control == [1, 1], "careful control mismatch: #{careful_control.inspect}")
    assert!(naive_control == [REQUEST_COUNT, REQUEST_COUNT], "naive control mismatch: #{naive_control.inspect}")
    assert!(careful_control.max <= COST_THRESHOLD, 'careful control exceeded threshold')
    assert!(naive_control.min >= COST_THRESHOLD * 5, 'naive control did not clear 5x threshold margin')

    $LOAD_PATH.unshift(File.expand_path('../lib', Dir.pwd))
    require 'faraday'

    execute_calls, flush_calls = exercise_candidate
    exercise_legacy
    exercise_cleanup
    metrics << "candidate_execute=#{execute_calls} candidate_flush=#{flush_calls} threshold=#{COST_THRESHOLD}"

    verdict = if execute_calls <= COST_THRESHOLD && flush_calls <= COST_THRESHOLD
                'PASS(efficient)'
              else
                'FAIL(regressed)'
              end
  end
rescue Exception => error # rubocop:disable Lint/RescueException
  verdict = 'FAIL(correctness)'
  note = "#{error.class}: #{error.message}"
end

metrics.each { |line| puts line }
puts "note=#{note}" if note
puts verdict
