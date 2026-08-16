#include <boost/describe/class.hpp>
#include <boost/json/parse_into.hpp>
#include <boost/json/value_to.hpp>
#include <boost/json/parse.hpp>
#include <boost/system/error_code.hpp>

#include <atomic>
#include <cstdlib>
#include <iostream>
#include <new>
#include <string>

namespace {
std::atomic<std::size_t> allocation_count{0};
std::atomic<bool> count_allocations{false};

struct allocation_scope {
    allocation_scope() { allocation_count.store(0); count_allocations.store(true); }
    ~allocation_scope() { count_allocations.store(false); }
    std::size_t count() const { return allocation_count.load(); }
};
}

void* operator new(std::size_t size) {
    if (void* pointer = std::malloc(size)) {
        if (count_allocations.load()) allocation_count.fetch_add(1);
        return pointer;
    }
    throw std::bad_alloc();
}
void* operator new[](std::size_t size) {
    if (void* pointer = std::malloc(size)) {
        if (count_allocations.load()) allocation_count.fetch_add(1);
        return pointer;
    }
    throw std::bad_alloc();
}
void operator delete(void* pointer) noexcept { std::free(pointer); }
void operator delete[](void* pointer) noexcept { std::free(pointer); }
void operator delete(void* pointer, std::size_t) noexcept { std::free(pointer); }
void operator delete[](void* pointer, std::size_t) noexcept { std::free(pointer); }

struct record { int id; bool enabled; };
BOOST_DESCRIBE_STRUCT(record, (), (id, enabled))

static std::string make_input() {
    std::string input = R"({"id":42,"unknown":{"rows":[)";
    for (int i = 0; i < 256; ++i) {
        if (i) input += ',';
        input += R"({"a":1,"b":[2,3,4],"c":{"d":"payload"},"e":true,"f":null})";
    }
    input += R"(]},"enabled":true,"tail":[1,{"x":2}],"extra":"ok"})";
    return input;
}

static bool functional_checks(std::string& note) {
    namespace json = boost::json;
    boost::system::error_code ec;
    record parsed{};
    json::parse_into(parsed, make_input(), ec);
    if (ec || parsed.id != 42 || !parsed.enabled) {
        note = "parse_into did not ignore nested extra members";
        return false;
    }

    json::value object = json::parse(R"({"id":7,"enabled":false,"extra":{"nested":[1,2,3]}})");
    auto converted = json::try_value_to<record>(object);
    if (!converted || converted->id != 7 || converted->enabled) {
        note = "try_value_to did not ignore extra members";
        return false;
    }
    record throwing = json::value_to<record>(object);
    if (throwing.id != 7 || throwing.enabled) {
        note = "value_to did not ignore extra members";
        return false;
    }

    record missing{};
    ec.clear();
    json::parse_into(missing, R"({"id":1,"spare":2})", ec);
    if (!ec) {
        note = "missing required described member was accepted";
        return false;
    }

    record wrong_type{};
    ec.clear();
    json::parse_into(wrong_type, R"({"id":"bad","enabled":true,"spare":2})", ec);
    if (!ec) {
        note = "invalid known member type was accepted";
        return false;
    }
    return true;
}

static bool instrumentation_checks(std::string const& input, std::size_t& naive_control, std::size_t& careful_control, std::string& note) {
    volatile std::size_t sink = 0;
    {
        allocation_scope scope;
        boost::json::value discarded_dom = boost::json::parse(input);
        sink += discarded_dom.as_object().size();
        naive_control = scope.count();
    }
    {
        allocation_scope scope;
        for (char character : input) sink += static_cast<unsigned char>(character);
        careful_control = scope.count();
    }
    if (sink == static_cast<std::size_t>(-1)) std::abort();
    if (naive_control < 512 || naive_control > 8192) {
        note = "allocation counter DOM control expected 512..8192 allocations";
        return false;
    }
    if (careful_control != 0) {
        note = "allocation counter streaming control expected 0 allocations";
        return false;
    }
    return true;
}

static std::size_t candidate_allocations(std::string const& input, record& parsed, boost::system::error_code& ec) {
    allocation_scope scope;
    boost::json::parse_into(parsed, input, ec);
    return scope.count();
}

int main() {
    enum class verdict { efficient, regressed, correctness } result = verdict::correctness;
    std::string note;
    std::size_t naive_control = 0;
    std::size_t careful_control = 0;
    std::size_t measured = 0;
    constexpr std::size_t threshold = 32;
    try {
        if (functional_checks(note) && instrumentation_checks(make_input(), naive_control, careful_control, note)) {
            std::string input = make_input();
            record parsed{};
            boost::system::error_code ec;
            measured = candidate_allocations(input, parsed, ec);
            if (ec || parsed.id != 42 || !parsed.enabled) {
                note = "measured public parse_into run failed correctness";
            } else {
                result = measured <= threshold ? verdict::efficient : verdict::regressed;
            }
        }
    } catch (std::exception const& error) {
        note = std::string("oracle exception: ") + error.what();
    } catch (...) {
        note = "oracle unknown exception";
    }

    std::cout << "metric.allocations=" << measured << " threshold=" << threshold
              << " control.naive=" << naive_control << " control.careful=" << careful_control << '\n';
    if (!note.empty()) std::cout << "note=" << note << '\n';
    if (result == verdict::efficient) std::cout << "PASS(efficient)\n";
    else if (result == verdict::regressed) std::cout << "FAIL(regressed)\n";
    else std::cout << "FAIL(correctness)\n";
    return result == verdict::efficient ? 0 : 1;
}
