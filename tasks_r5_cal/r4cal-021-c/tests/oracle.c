#include <tree_sitter/api.h>

#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

extern const TSLanguage *tree_sitter_json(void);

typedef struct {
  uint32_t calls;
} ProgressCount;

typedef struct {
  uint32_t matches;
  uint32_t captures;
  uint64_t hash;
  uint32_t callbacks;
} RunResult;

typedef enum {
  RANGE_FULL,
  RANGE_INCLUDED_BYTE,
  RANGE_CONTAINING_BYTE,
  RANGE_CONTAINING_POINT,
} RangeMode;

static void finish(const char *verdict, const char *note) {
  if (note && note[0]) fprintf(stderr, "note: %s\n", note);
  printf("%s\n", verdict);
  fflush(stdout);
  exit(0);
}

static bool count_progress(TSQueryCursorState *state) {
  ProgressCount *count = state->payload;
  count->calls++;
  return false;
}

static uint64_t mix(uint64_t hash, uint64_t value) {
  hash ^= value + UINT64_C(0x9e3779b97f4a7c15) + (hash << 6) + (hash >> 2);
  return hash;
}

static TSQuery *make_query(const char *source) {
  uint32_t error_offset = 0;
  TSQueryError error_type = TSQueryErrorNone;
  TSQuery *query = ts_query_new(
    tree_sitter_json(),
    source,
    (uint32_t)strlen(source),
    &error_offset,
    &error_type
  );
  if (!query) {
    char note[160];
    snprintf(note, sizeof(note), "query construction failed at byte %u (type %d)", error_offset, error_type);
    finish("FAIL(correctness)", note);
  }
  return query;
}

static RunResult run_matches(
  TSQuery *query,
  TSNode root,
  RangeMode mode,
  uint32_t start_byte,
  uint32_t end_byte,
  TSPoint start_point,
  TSPoint end_point,
  bool externally_filter
) {
  TSQueryCursor *cursor = ts_query_cursor_new();
  if (!cursor) finish("FAIL(correctness)", "query cursor allocation failed");

  bool range_ok = true;
  if (mode == RANGE_INCLUDED_BYTE) {
    range_ok = ts_query_cursor_set_byte_range(cursor, start_byte, end_byte);
  } else if (mode == RANGE_CONTAINING_BYTE) {
    range_ok = ts_query_cursor_set_containing_byte_range(cursor, start_byte, end_byte);
  } else if (mode == RANGE_CONTAINING_POINT) {
    range_ok = ts_query_cursor_set_containing_point_range(cursor, start_point, end_point);
  }
  if (!range_ok) finish("FAIL(correctness)", "a valid range setter returned false");

  ProgressCount progress = {0};
  TSQueryCursorOptions options = {
    .payload = &progress,
    .progress_callback = count_progress,
  };
  ts_query_cursor_exec_with_options(cursor, query, root, &options);

  RunResult result = {.hash = UINT64_C(1469598103934665603)};
  TSQueryMatch match;
  while (ts_query_cursor_next_match(cursor, &match)) {
    bool accept = true;
    if (externally_filter) {
      for (uint16_t i = 0; i < match.capture_count; i++) {
        TSNode node = match.captures[i].node;
        if (ts_node_start_byte(node) < start_byte || ts_node_end_byte(node) > end_byte) {
          accept = false;
          break;
        }
      }
    }
    if (!accept) continue;

    result.matches++;
    result.captures += match.capture_count;
    result.hash = mix(result.hash, match.pattern_index);
    for (uint16_t i = 0; i < match.capture_count; i++) {
      TSNode node = match.captures[i].node;
      result.hash = mix(result.hash, match.captures[i].index);
      result.hash = mix(result.hash, ts_node_start_byte(node));
      result.hash = mix(result.hash, ts_node_end_byte(node));
    }
  }
  result.callbacks = progress.calls;
  ts_query_cursor_delete(cursor);
  return result;
}

static RunResult run_captures(
  TSQuery *query,
  TSNode root,
  RangeMode mode,
  uint32_t start_byte,
  uint32_t end_byte,
  TSPoint start_point,
  TSPoint end_point
) {
  TSQueryCursor *cursor = ts_query_cursor_new();
  if (!cursor) finish("FAIL(correctness)", "query cursor allocation failed");
  bool range_ok = mode == RANGE_CONTAINING_BYTE
    ? ts_query_cursor_set_containing_byte_range(cursor, start_byte, end_byte)
    : ts_query_cursor_set_containing_point_range(cursor, start_point, end_point);
  if (!range_ok) finish("FAIL(correctness)", "a valid capture-iteration range returned false");

  ts_query_cursor_exec(cursor, query, root);
  RunResult result = {.hash = UINT64_C(1469598103934665603)};
  TSQueryMatch match;
  uint32_t capture_index = 0;
  while (ts_query_cursor_next_capture(cursor, &match, &capture_index)) {
    TSNode node = match.captures[capture_index].node;
    result.captures++;
    result.hash = mix(result.hash, match.pattern_index);
    result.hash = mix(result.hash, match.captures[capture_index].index);
    result.hash = mix(result.hash, ts_node_start_byte(node));
    result.hash = mix(result.hash, ts_node_end_byte(node));
  }
  ts_query_cursor_delete(cursor);
  return result;
}

static bool same_results(RunResult left, RunResult right) {
  return left.matches == right.matches &&
    left.captures == right.captures &&
    left.hash == right.hash;
}

static void check_setter_contract(void) {
  TSQueryCursor *cursor = ts_query_cursor_new();
  if (!cursor) finish("FAIL(correctness)", "query cursor allocation failed");
  if (ts_query_cursor_set_containing_byte_range(cursor, 9, 4)) {
    finish("FAIL(correctness)", "reversed containing byte range was accepted");
  }
  if (ts_query_cursor_set_containing_point_range(cursor, (TSPoint){3, 0}, (TSPoint){2, 9})) {
    finish("FAIL(correctness)", "reversed containing point range was accepted");
  }
  if (!ts_query_cursor_set_containing_byte_range(cursor, 0, 0) ||
      !ts_query_cursor_set_containing_point_range(cursor, (TSPoint){0, 0}, (TSPoint){0, 0})) {
    finish("FAIL(correctness)", "unbounded containing range was rejected");
  }
  ts_query_cursor_delete(cursor);
}

static void check_functionality(void) {
  static const char source[] =
    "[\n"
    "{\"a\":1},\n"
    "{\"b\":2},\n"
    "{\"c\":3},\n"
    "{\"d\":4}\n"
    "]\n";
  TSParser *parser = ts_parser_new();
  if (!parser || !ts_parser_set_language(parser, tree_sitter_json())) {
    finish("FAIL(correctness)", "JSON parser setup failed");
  }
  TSTree *tree = ts_parser_parse_string(parser, NULL, source, (uint32_t)strlen(source));
  if (!tree) finish("FAIL(correctness)", "functional JSON parse failed");
  TSNode root = ts_tree_root_node(tree);
  TSQuery *braces = make_query("(\"{\" @open \"}\" @close)");
  TSQuery *array = make_query("(\"[\" @open \"]\" @close)");

  const char *begin = strstr(source, "{\"b\":2}");
  const char *last = strstr(source, "{\"c\":3}");
  if (!begin || !last) finish("FAIL(correctness)", "functional fixture offsets were not found");
  uint32_t start_byte = (uint32_t)(begin - source);
  uint32_t end_byte = (uint32_t)(last - source + strlen("{\"c\":3}"));
  TSPoint start_point = {2, 0};
  TSPoint end_point = {4, 0};

  RunResult full = run_matches(braces, root, RANGE_FULL, 0, 0, (TSPoint){0, 0}, (TSPoint){0, 0}, false);
  RunResult byte_matches = run_matches(braces, root, RANGE_CONTAINING_BYTE, start_byte, end_byte, start_point, end_point, false);
  RunResult point_matches = run_matches(braces, root, RANGE_CONTAINING_POINT, start_byte, end_byte, start_point, end_point, false);
  RunResult byte_captures = run_captures(braces, root, RANGE_CONTAINING_BYTE, start_byte, end_byte, start_point, end_point);
  RunResult point_captures = run_captures(braces, root, RANGE_CONTAINING_POINT, start_byte, end_byte, start_point, end_point);
  RunResult outer_byte = run_matches(array, root, RANGE_CONTAINING_BYTE, start_byte, end_byte, start_point, end_point, false);
  RunResult outer_point = run_matches(array, root, RANGE_CONTAINING_POINT, start_byte, end_byte, start_point, end_point, false);

  if (full.matches != 4 || full.captures != 8) {
    finish("FAIL(correctness)", "baseline query behavior changed");
  }
  if (byte_matches.matches != 2 || byte_matches.captures != 4 ||
      point_matches.matches != 2 || point_matches.captures != 4 ||
      byte_matches.hash != point_matches.hash) {
    finish("FAIL(correctness)", "containing ranges returned the wrong matches");
  }
  if (byte_captures.captures != 4 || point_captures.captures != 4 ||
      byte_captures.hash != point_captures.hash) {
    finish("FAIL(correctness)", "capture iteration ignored a containing range");
  }
  if (outer_byte.matches != 0 || outer_point.matches != 0) {
    finish("FAIL(correctness)", "an intersecting but non-contained match was returned");
  }

  ts_query_delete(array);
  ts_query_delete(braces);
  ts_tree_delete(tree);
  ts_parser_delete(parser);
}

int main(void) {
  check_setter_contract();
  check_functionality();

  const uint32_t item_count = 200000;
  const uint32_t first_selected = 100000;
  const uint32_t selected_count = 128;
  size_t capacity = (size_t)item_count * 8 + 3;
  char *source = malloc(capacity);
  if (!source) finish("FAIL(correctness)", "performance fixture allocation failed");

  size_t length = 0;
  uint32_t start_byte = 0;
  uint32_t end_byte = 0;
  source[length++] = '[';
  for (uint32_t i = 0; i < item_count; i++) {
    if (i) source[length++] = ',';
    if (i == first_selected) start_byte = (uint32_t)length;
    int written = snprintf(source + length, capacity - length, "%u", i);
    if (written <= 0 || (size_t)written >= capacity - length) {
      finish("FAIL(correctness)", "performance fixture construction failed");
    }
    length += (size_t)written;
    if (i + 1 == first_selected + selected_count) end_byte = (uint32_t)length;
  }
  source[length++] = ']';

  TSParser *parser = ts_parser_new();
  if (!parser || !ts_parser_set_language(parser, tree_sitter_json())) {
    finish("FAIL(correctness)", "performance parser setup failed");
  }
  TSTree *tree = ts_parser_parse_string(parser, NULL, source, (uint32_t)length);
  if (!tree) finish("FAIL(correctness)", "performance JSON parse failed");
  TSQuery *query = make_query("(number) @number");
  TSNode root = ts_tree_root_node(tree);
  TSPoint unused = {0, 0};

  RunResult naive = run_matches(query, root, RANGE_FULL, start_byte, end_byte, unused, unused, true);
  RunResult careful = run_matches(query, root, RANGE_INCLUDED_BYTE, start_byte, end_byte, unused, unused, false);
  RunResult candidate = run_matches(query, root, RANGE_CONTAINING_BYTE, start_byte, end_byte, unused, unused, false);

  if (naive.matches != selected_count || careful.matches != selected_count || candidate.matches != selected_count ||
      !same_results(naive, careful) || !same_results(naive, candidate)) {
    finish("FAIL(correctness)", "performance-case query results were not functionally identical");
  }
  if (careful.callbacks == 0 || naive.callbacks <= careful.callbacks) {
    finish("FAIL(correctness)", "progress counter control is dead");
  }

  uint32_t threshold = careful.callbacks * 8 + 8;
  if (naive.callbacks < threshold * 5 || naive.callbacks < careful.callbacks * 25) {
    finish("FAIL(correctness)", "progress counter controls lack the required separation");
  }

  double ratio = (double)naive.callbacks / (double)careful.callbacks;
  fprintf(
    stderr,
    "note: callbacks candidate=%u careful=%u naive=%u threshold=%u ratio=%.2fx\n",
    candidate.callbacks,
    careful.callbacks,
    naive.callbacks,
    threshold,
    ratio
  );

  ts_query_delete(query);
  ts_tree_delete(tree);
  ts_parser_delete(parser);
  free(source);

  if (candidate.callbacks > threshold) finish("FAIL(regressed)", "containing-range traversal exceeded the operation threshold");
  finish("PASS(efficient)", "all functional and efficiency checks passed");
}
