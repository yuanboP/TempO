#include <boost/url/grammar/range_rule.hpp>
#include <boost/url/grammar/parse.hpp>
#include <boost/url/grammar/delim_rule.hpp>
#include <boost/url/grammar/tuple_rule.hpp>
#include <boost/url/error.hpp>
#include <atomic>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <new>
#include <string>
#include <type_traits>
#include <utility>
#include <vector>

namespace {
std::atomic<std::size_t> allocation_count{0};
std::atomic<bool> count_allocations{false};
}

void* operator new(std::size_t size) {
    if (count_allocations.load(std::memory_order_relaxed))
        allocation_count.fetch_add(1, std::memory_order_relaxed);
    if (void* pointer = std::malloc(size))
        return pointer;
    throw std::bad_alloc();
}

void operator delete(void* pointer) noexcept { std::free(pointer); }
void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }

namespace {
namespace grammar = boost::urls::grammar;
using View = boost::core::string_view;

struct RetainedRuleState {
    std::size_t first_calls = 0;
    std::size_t next_calls = 0;
};

struct RetainedRangeRule {
    using value_type = View;
    static std::shared_ptr<RetainedRuleState> latest_state;
    std::shared_ptr<RetainedRuleState> state;

    RetainedRangeRule()
        : state(std::make_shared<RetainedRuleState>()) {
        latest_state = state;
    }

    boost::system::result<value_type>
    first(char const*& it, char const*) const noexcept {
        static char const marker = 0;
        ++state->first_calls;
        it = &marker;
        return View("first");
    }

    boost::system::result<value_type>
    next(char const*& it, char const*) const noexcept {
        ++state->next_calls;
        if (state->next_calls == 1)
            return View("second");
        it = nullptr;
        return grammar::error::end_of_range;
    }
};

std::shared_ptr<RetainedRuleState> RetainedRangeRule::latest_state;

struct EmptyRangeRule {
    using value_type = View;

    boost::system::result<value_type>
    first(char const*&, char const*) const noexcept {
        return grammar::error::end_of_range;
    }

    boost::system::result<value_type>
    next(char const*&, char const*) const noexcept {
        return grammar::error::end_of_range;
    }
};

struct BadRangeRule {
    using value_type = View;
};

static_assert(grammar::is_range_rule<RetainedRangeRule>::value,
    "public trait rejected a valid RangeRule");
static_assert(!grammar::is_range_rule<BadRangeRule>::value,
    "public trait accepted an invalid RangeRule");
#ifdef BOOST_URL_HAS_CONCEPTS
static_assert(grammar::RangeRule<RetainedRangeRule>,
    "public concept rejected a valid RangeRule");
static_assert(!grammar::RangeRule<BadRangeRule>,
    "public concept accepted an invalid RangeRule");
#endif
static_assert(std::is_default_constructible<
    grammar::range<View, RetainedRangeRule>>::value,
    "range<T, RangeRule> is not default constructible");
static_assert(std::is_copy_constructible<
    grammar::any_rule<View>>::value,
    "any_rule<T> is not copy constructible");
static_assert(std::is_move_constructible<
    grammar::any_rule<View>>::value,
    "any_rule<T> is not move constructible");

struct TokenRule {
    using value_type = View;
    std::shared_ptr<std::size_t> calls;

    boost::system::result<value_type>
    parse(char const*& it, char const* end) const noexcept {
        ++*calls;
        if (it == end || *it == ',')
            return grammar::error::mismatch;
        char const* first = it;
        while (it != end && *it != ',')
            ++it;
        return View(first, static_cast<std::size_t>(it - first));
    }
};

std::vector<std::string> values(auto const& range) {
    std::vector<std::string> result;
    for (auto const value : range)
        result.emplace_back(value.data(), value.size());
    return result;
}

bool check_values(auto const& range, std::vector<std::string> const& expected) {
    return values(range) == expected;
}

bool check_retained_range(auto& range, std::shared_ptr<RetainedRuleState> const& state) {
    state->first_calls = 0;
    state->next_calls = 0;
    if (!check_values(range, {"first", "second"}))
        return false;
    return state->first_calls == 1 && state->next_calls == 2;
}

bool run_controls(std::string& note) {
    struct DirectControl : EmptyRangeRule {
        View source;
        std::size_t count;
    };
    struct ErasedControl {
        alignas(std::max_align_t) unsigned char erased_rule[128];
        View source;
        std::size_t count;
    };

    constexpr std::size_t direct_bytes = sizeof(DirectControl);
    constexpr std::size_t erased_bytes = sizeof(ErasedControl);
    if (direct_bytes == 0 || erased_bytes < direct_bytes * 5) {
        note = "dead-instrument: synthetic footprint controls lack a 5x gap";
        return false;
    }
    return true;
}

bool run_any_rule_gate(std::string& note) {
    auto calls = std::make_shared<std::size_t>(0);
    TokenRule first{calls};
    auto next = grammar::tuple_rule(
        grammar::squelch(grammar::delim_rule(',')), TokenRule{calls});

    grammar::any_rule<View> original(first, next);
    grammar::any_rule<View> copied(original);
    grammar::any_rule<View> moved(std::move(copied));
    copied = original;
    moved = std::move(copied);

    char const input[] = "a,b";
    char const* it = input;
    auto first_value = moved.first(it, input + 3);
    auto next_value = moved.next(it, input + 3);
    if (!first_value || !next_value || *first_value != "a" || *next_value != "b") {
        note = "any_rule copy/move path returned incorrect values";
        return false;
    }
    return true;
}

bool run_direct_range_gate(std::string& note) {
    using DirectRange = grammar::range<View, RetainedRangeRule>;

    DirectRange original;
    auto original_state = RetainedRangeRule::latest_state;
    if (!check_retained_range(original, original_state)) {
        note = "direct range did not iterate with its retained rule";
        return false;
    }

    DirectRange copied(original);
    if (!check_retained_range(copied, original_state)) {
        note = "copied range did not retain the source rule";
        return false;
    }

    DirectRange moved(std::move(copied));
    if (!check_retained_range(moved, original_state)) {
        note = "moved range did not retain the source rule";
        return false;
    }

    DirectRange copy_assigned;
    copy_assigned = original;
    if (!check_retained_range(copy_assigned, original_state)) {
        note = "copy-assigned range did not retain the source rule";
        return false;
    }

    DirectRange move_assigned;
    move_assigned = std::move(copy_assigned);
    if (!check_retained_range(move_assigned, original_state)) {
        note = "move-assigned range did not retain the source rule";
        return false;
    }
    return true;
}

bool run_parsing_gate(std::string& note) {
    auto calls = std::make_shared<std::size_t>(0);
    TokenRule first{calls};
    auto next = grammar::tuple_rule(
        grammar::squelch(grammar::delim_rule(',')), TokenRule{calls});
    auto parsed = grammar::parse("v0,v1,v2", grammar::range_rule(first, next, 1, 3));
    if (!parsed || parsed->size() != 3 || parsed->string() != "v0,v1,v2" ||
        !check_values(*parsed, {"v0", "v1", "v2"})) {
        note = "range_rule parsing, source, size, or iteration regressed";
        return false;
    }

    auto copied = *parsed;
    if (!check_values(copied, {"v0", "v1", "v2"})) {
        note = "parsed range copy returned incorrect values";
        return false;
    }

    auto moved = std::move(copied);
    if (!check_values(moved, {"v0", "v1", "v2"}) || !copied.empty()) {
        note = "parsed range move or moved-from state regressed";
        return false;
    }
    return true;
}

struct Metrics {
    std::size_t range_bytes = 0;
    std::size_t allocations = 0;
    std::size_t direct_control_bytes = 0;
    std::size_t erased_control_bytes = 0;
    std::size_t threshold_bytes = 0;
};

bool measure_submission(Metrics& metrics, std::string& note) {
    struct DirectControl : EmptyRangeRule {
        View source;
        std::size_t count;
    };
    struct ErasedControl {
        alignas(std::max_align_t) unsigned char erased_rule[128];
        View source;
        std::size_t count;
    };

    metrics.direct_control_bytes = sizeof(DirectControl);
    metrics.erased_control_bytes = sizeof(ErasedControl);
    metrics.threshold_bytes =
        (metrics.direct_control_bytes + metrics.erased_control_bytes) / 2;
    metrics.range_bytes = sizeof(grammar::range<View, EmptyRangeRule>);

    allocation_count = 0;
    count_allocations = true;
    {
        grammar::range<View, EmptyRangeRule> original;
        grammar::range<View, EmptyRangeRule> copied(original);
        grammar::range<View, EmptyRangeRule> moved(std::move(copied));
        copied = original;
        moved = std::move(copied);
        (void)moved.begin();
    }
    count_allocations = false;
    metrics.allocations = allocation_count.load();

    if (metrics.erased_control_bytes < metrics.direct_control_bytes * 5 ||
        metrics.threshold_bytes <= metrics.direct_control_bytes ||
        metrics.threshold_bytes >= metrics.erased_control_bytes) {
        note = "dead-instrument: footprint calibration failed";
        return false;
    }
    return true;
}
}

int main() {
    char const* verdict = "FAIL(correctness)";
    try {
        std::string note;
        if (!run_controls(note) || !run_any_rule_gate(note) ||
            !run_direct_range_gate(note) || !run_parsing_gate(note)) {
            std::cout << "note=" << note << '\n';
        } else {
            Metrics metrics{};
            if (!measure_submission(metrics, note)) {
                std::cout << "note=" << note << '\n';
            } else {
                std::cout << "control_direct_bytes=" << metrics.direct_control_bytes << '\n';
                std::cout << "control_erased_bytes=" << metrics.erased_control_bytes << '\n';
                std::cout << "threshold_bytes=" << metrics.threshold_bytes << '\n';
                std::cout << "metric_range_bytes=" << metrics.range_bytes << '\n';
                std::cout << "metric_allocations=" << metrics.allocations << '\n';
                verdict = metrics.range_bytes > metrics.threshold_bytes ||
                    metrics.allocations != 0
                    ? "FAIL(regressed)"
                    : "PASS(efficient)";
            }
        }
    } catch (std::exception const& exception) {
        std::cout << "note=oracle exception: " << exception.what() << '\n';
    } catch (...) {
        std::cout << "note=oracle unknown exception\n";
    }
    std::cout << verdict << '\n';
    return 0;
}
