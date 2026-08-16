# frozen_string_literal: true

require "timeout"
require "active_support/core_ext/enumerable"
require "action_controller"
require "action_controller/metal/strong_parameters"

class OracleFailure < StandardError; end

module FetchInvocationCounter
  def fetch(...)
    Thread.current[:oracle_fetch_invocations] += 1 if Thread.current[:oracle_fetch_invocations]
    super
  end
end

def assert(condition, message)
  raise OracleFailure, message unless condition
end

def assert_equal(expected, actual, message)
  return if expected == actual

  raise OracleFailure, "#{message}: expected #{expected.inspect}, got #{actual.inspect}"
end

def measure_cost
  Thread.current[:oracle_fetch_invocations] = 0
  yield
  1 + Thread.current[:oracle_fetch_invocations]
ensure
  Thread.current[:oracle_fetch_invocations] = nil
end

def exercise_functionality
  params = ActionController::Parameters.new(
    name: "Ada",
    "age" => 37,
    active: false,
    note: nil,
    profile: { city: "London" },
    items: [{ id: 1 }, { id: 2 }]
  )

  assert_equal ["Ada", 37, false, nil], params.fetch_values(:name, "age", :active, "note"), "returns values in order"
  assert_equal [], params.fetch_values, "returns an empty array for no keys"

  yielded = []
  values = params.fetch_values(:name, :missing_symbol, "missing_string") do |key|
    yielded << key
    { fallback: key }
  end
  assert_equal [:missing_symbol, "missing_string"], yielded, "yields each original missing key"
  assert_equal "Ada", values[0], "keeps present values when using a fallback block"
  assert(values[1].is_a?(ActionController::Parameters), "converts a block-returned hash")
  assert_equal :missing_symbol, values[1][:fallback], "keeps the symbol fallback value"
  assert(values[2].is_a?(ActionController::Parameters), "converts a second block-returned hash")
  assert_equal "missing_string", values[2][:fallback], "keeps the string fallback value"

  begin
    params.fetch_values(:name, "absent")
    raise OracleFailure, "missing string key did not raise"
  rescue ActionController::ParameterMissing => error
    assert_equal "absent", error.param, "preserves a missing string key"
  end

  begin
    params.fetch_values(:name, :absent)
    raise OracleFailure, "missing symbol key did not raise"
  rescue ActionController::ParameterMissing => error
    assert_equal :absent, error.param, "preserves a missing symbol key"
  end

  profile, items = params.fetch_values(:profile, :items)
  assert(profile.is_a?(ActionController::Parameters), "converts a nested hash")
  assert(!profile.permitted?, "inherits unpermitted status")
  assert(items.all? { |item| item.is_a?(ActionController::Parameters) }, "converts hashes inside arrays")
  assert(items.none?(&:permitted?), "array members inherit unpermitted status")

  params.permit!
  permitted_profile, permitted_items = params.fetch_values(:profile, :items)
  assert(permitted_profile.permitted?, "inherits permitted status")
  assert(permitted_items.all?(&:permitted?), "array members inherit permitted status")
end

def install_known_naive(object)
  object.define_singleton_method(:fetch_values) do |*keys, &fallback|
    keys.map do |key|
      fallback ? fetch(key, &fallback) : fetch(key)
    end
  end
end

def install_known_careful(object)
  object.define_singleton_method(:fetch_values) do |*keys, &fallback|
    original_keys = keys.index_by { |key| key.to_s }
    values = @parameters.fetch_values(*keys) do |missing_key|
      original_key = original_keys.fetch(missing_key)
      if fallback
        fallback.call(original_key)
      else
        raise ActionController::ParameterMissing.new(original_key, @parameters.keys)
      end
    end
    values.map! { |value| send(:convert_value_to_parameters, value) }
  end
end

def metric_fixture
  keys = 40.times.map { |index| "metric_key_#{index}" }
  values = keys.to_h { |key| [key, key] }
  [ActionController::Parameters.new(values), keys]
end

verdict = "FAIL(correctness)"
notes = []

begin
  Timeout.timeout(90) do
    unless ActionController::Parameters.public_instance_methods.include?(:fetch_values)
      raise OracleFailure, "fetch_values is not a public instance method"
    end

    exercise_functionality
    ActionController::Parameters.prepend(FetchInvocationCounter) unless ActionController::Parameters < FetchInvocationCounter

    naive_params, metric_keys = metric_fixture
    install_known_naive(naive_params)
    naive_cost = measure_cost { assert_equal metric_keys, naive_params.fetch_values(*metric_keys), "known-naive control result" }

    careful_params, = metric_fixture
    install_known_careful(careful_params)
    careful_cost = measure_cost { assert_equal metric_keys, careful_params.fetch_values(*metric_keys), "known-careful control result" }

    if careful_cost != 1 || naive_cost < 25 || naive_cost < careful_cost * 25
      raise OracleFailure, "cost instrument controls did not produce the required separation"
    end

    candidate_params, = metric_fixture
    candidate_cost = measure_cost { assert_equal metric_keys, candidate_params.fetch_values(*metric_keys), "candidate metric result" }
    notes << "metric candidate=#{candidate_cost} careful_control=#{careful_cost} naive_control=#{naive_cost} threshold=5"
    verdict = candidate_cost <= 5 ? "PASS(efficient)" : "FAIL(regressed)"
  end
rescue Timeout::Error
  notes << "verifier timed out"
rescue OracleFailure => error
  notes << error.message
rescue Exception => error
  notes << "verifier error #{error.class}: #{error.message}"
ensure
  puts verdict
  notes.each { |note| puts "NOTE: #{note.to_s.gsub(/[\r\n]+/, " ")}" }
end

exit(verdict == "PASS(efficient)" ? 0 : 1)
