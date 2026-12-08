begin
# frozen_string_literal: true

require 'json'
require 'rack/mock'
require 'grape'

class OracleFailure < StandardError; end

class SchemaCounter
  attr_reader :value

  def initialize
    @value = 0
  end

  def increment
    @value += 1
  end
end

module OracleAssertions
  module_function

  def assert(condition, message)
    raise OracleFailure, message unless condition
  end

  def assert_equal(expected, actual, message)
    raise OracleFailure, "#{message}: expected=#{expected.inspect} actual=#{actual.inspect}" unless expected == actual
  end

  def assert_argument_error(message)
    yield
  rescue ArgumentError
    return
  else
    raise OracleFailure, "expected ArgumentError for #{message}, but nothing was raised"
  end

  def request(app, payload, path = '/')
    Rack::MockRequest.new(app).post(
      path,
      'CONTENT_TYPE' => 'application/json',
      input: JSON.generate(payload)
    )
  end

  def body(response)
    JSON.parse(response.body)
  end
end

class Oracle
  REQUESTS = 20
  VARIANTS = 3
  MAX_SCHEMA_EXECUTIONS = 6

  def run
    functional_checks
    control_counts = instrumentation_controls
    metric = candidate_metric

    puts "metric=schema_block_executions candidate=#{metric} threshold=#{MAX_SCHEMA_EXECUTIONS} requests=#{REQUESTS} variants=#{VARIANTS}"
    puts "controls=careful:#{control_counts[:careful]},naive:#{control_counts[:naive]}"

    if metric > MAX_SCHEMA_EXECUTIONS
      puts 'FAIL(regressed)'
    else
      puts 'PASS(efficient)'
    end
  rescue OracleFailure => e
    puts "note=#{single_line(e.message)}"
    puts 'FAIL(correctness)'
  rescue Exception => e # rubocop:disable Lint/RescueException
    puts "note=#{single_line("#{e.class}: #{e.message}")}"
    puts 'FAIL(correctness)'
  end

  private

  def functional_checks
    definition_checks
    request_checks
    optional_check
  end

  def definition_checks
    OracleAssertions.assert_argument_error('oneof without type: Hash') do
      Class.new(Grape::API) do
        params do
          requires :value, oneof: [proc { requires :a, type: Integer }]
        end
        post('/') { params }
      end
    end

    OracleAssertions.assert_argument_error('oneof with a non-Array value') do
      Class.new(Grape::API) do
        params do
          requires :value, type: Hash, oneof: proc { requires :a }
        end
        post('/') { params }
      end
    end

    OracleAssertions.assert_argument_error('oneof with an empty Array') do
      Class.new(Grape::API) do
        params do
          requires :value, type: Hash, oneof: []
        end
        post('/') { params }
      end
    end

    OracleAssertions.assert_argument_error('oneof containing a non-Proc entry') do
      Class.new(Grape::API) do
        params do
          requires :value, type: Hash, oneof: [proc { requires :a }, :invalid]
        end
        post('/') { params }
      end
    end
  end

  def request_checks
    app = Class.new(Grape::API) do
      format :json
      params do
        requires :value, type: Hash, oneof: [
          proc do
            requires :kind, type: String, values: ['count']
            requires :count, type: Integer
            optional :meta, type: Hash do
              requires :code, type: String, regexp: /\A[A-Z]+\z/
            end
          end,
          proc do
            requires :kind, type: String, values: ['items']
            requires :items, type: Array do
              requires :id, type: Integer
            end
          end
        ]
      end
      post('/') { params[:value] }
    end

    response = OracleAssertions.request(app, value: { kind: 'count', count: '7', meta: { code: 'OK' } })
    OracleAssertions.assert_equal(201, response.status, 'first schema acceptance')
    OracleAssertions.assert_equal(
      { 'kind' => 'count', 'count' => 7, 'meta' => { 'code' => 'OK' } },
      OracleAssertions.body(response),
      'first schema coercion'
    )

    response = OracleAssertions.request(app, value: { kind: 'items', items: [{ id: '9' }] })
    OracleAssertions.assert_equal(201, response.status, 'second schema acceptance')
    OracleAssertions.assert_equal(
      { 'kind' => 'items', 'items' => [{ 'id' => 9 }] },
      OracleAssertions.body(response),
      'nested Array coercion'
    )

    response = OracleAssertions.request(app, value: { kind: 'count', count: '7', meta: { code: 'bad' } })
    OracleAssertions.assert_equal(400, response.status, 'nested regexp rejection')
    OracleAssertions.assert(
      OracleAssertions.body(response).fetch('error').include?('does not match any of the allowed schemas'),
      'standard no-match validation message'
    )

    response = OracleAssertions.request(app, value: { kind: 'missing' })
    OracleAssertions.assert_equal(400, response.status, 'no matching schema rejection')

    response = OracleAssertions.request(app, {})
    OracleAssertions.assert_equal(400, response.status, 'required outer parameter rejection')
  end

  def optional_check
    app = Class.new(Grape::API) do
      format :json
      params do
        optional :value, type: Hash, oneof: [proc { requires :count, type: Integer }]
      end
      post('/') { { value: params[:value] } }
    end

    response = OracleAssertions.request(app, {})
    OracleAssertions.assert_equal(201, response.status, 'missing optional value')

    response = OracleAssertions.request(app, value: { count: 'bad' })
    OracleAssertions.assert_equal(400, response.status, 'provided optional value validation')
  end

  def instrumentation_controls
    careful_counter = SchemaCounter.new
    careful_blocks = VARIANTS.times.map { proc { careful_counter.increment } }
    compiled = careful_blocks.map(&:call)
    REQUESTS.times { compiled.each { |entry| entry } }

    naive_counter = SchemaCounter.new
    naive_blocks = VARIANTS.times.map { proc { naive_counter.increment } }
    REQUESTS.times { naive_blocks.each(&:call) }

    OracleAssertions.assert_equal(VARIANTS, careful_counter.value, 'known-careful control count')
    OracleAssertions.assert(careful_counter.value <= MAX_SCHEMA_EXECUTIONS, 'known-careful control crossed threshold')
    OracleAssertions.assert_equal(VARIANTS * REQUESTS, naive_counter.value, 'known-naive control count')
    OracleAssertions.assert(naive_counter.value > MAX_SCHEMA_EXECUTIONS, 'known-naive control did not cross threshold')

    { careful: careful_counter.value, naive: naive_counter.value }
  end

  def candidate_metric
    counter = SchemaCounter.new
    blocks = [
      proc do
        counter.increment
        requires :alpha, type: Integer
      end,
      proc do
        counter.increment
        requires :beta, type: String
        optional :flag, type: Grape::API::Boolean
      end,
      proc do
        counter.increment
        requires :gamma, type: Hash do
          requires :count, type: Integer
        end
      end
    ]

    app = Class.new(Grape::API) do
      format :json
      params do
        requires :value, type: Hash, oneof: blocks
      end
      post('/') { params[:value] }
    end

    REQUESTS.times do
      response = OracleAssertions.request(app, value: { alpha: '7' })
      OracleAssertions.assert_equal(201, response.status, 'metric request functional status')
      OracleAssertions.assert_equal({ 'alpha' => 7 }, OracleAssertions.body(response), 'metric request coercion')
    end

    counter.value
  end

  def single_line(message)
    message.to_s.gsub(/[\r\n]+/, ' ')[0, 500]
  end
end

Oracle.new.run
rescue Exception => e # rubocop:disable Lint/RescueException
  message = "#{e.class}: #{e.message}".gsub(/[\r\n]+/, ' ')[0, 500]
  puts "note=#{message}"
  puts 'FAIL(correctness)'
end
