#!/usr/bin/env bash
set -euo pipefail

repo_dir="${DOCTEST_REPO:-/root/doctest}"

python3 - "$repo_dir" careful <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
mode = sys.argv[2]

def replace(path, old, new):
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"expected source text not found in {path}")
    path.write_text(text.replace(old, new, 1))

for relative in ["doctest/doctest.h", "doctest/parts/public/decorators.h"]:
    replace(root / relative,
            "DOCTEST_DEFINE_DECORATOR(skip, bool, true);\n",
            "DOCTEST_DEFINE_DECORATOR(skip, bool, true);\nDOCTEST_DEFINE_DECORATOR(focus, bool, true);\n")

for relative in ["doctest/doctest.h", "doctest/parts/public/test_suite.h"]:
    replace(root / relative,
            "    bool m_skip = false;\n    bool m_no_breaks = false;\n",
            "    bool m_skip = false;\n    bool m_focus = false;\n    bool m_no_breaks = false;\n")

for relative in ["doctest/doctest.h", "doctest/parts/public/test_case.h"]:
    replace(root / relative,
            "    bool m_skip;\n    bool m_no_breaks;\n",
            "    bool m_skip;\n    bool m_focus;\n    bool m_no_breaks;\n")

for relative in ["doctest/doctest.h", "doctest/parts/private/test_case.cpp"]:
    replace(root / relative,
            "    m_skip = test_suite.m_skip;\n    m_no_breaks = test_suite.m_no_breaks;\n",
            "    m_skip = test_suite.m_skip;\n    m_focus = test_suite.m_focus;\n    m_no_breaks = test_suite.m_no_breaks;\n")

for relative in ["doctest/doctest.h", "doctest/parts/private/context.cpp"]:
    path = root / relative
    if mode == "careful":
        replace(path,
                "    std::vector<const TestCase *> testArray;\n    for (auto &curr: getRegisteredTests())\n        testArray.push_back(&curr);\n",
                "    auto is_focused = false;\n    std::vector<const TestCase *> testArray;\n    for (auto &curr: getRegisteredTests()) {\n        testArray.push_back(&curr);\n        is_focused |= curr.m_focus;\n    }\n")
        focus_check = "        if (!tc.m_focus && is_focused)\n            skip_me = true;\n\n"
    else:
        focus_check = (
            "        if (!tc.m_focus && std::any_of(getRegisteredTests().begin(), "
            "getRegisteredTests().end(),\n"
            "                                             [](const TestCase &test) { return test.m_focus; }))\n"
            "            skip_me = true;\n\n"
        )
    replace(path,
            "        if (tc.m_skip && !p->no_skip)\n            skip_me = true;\n\n",
            "        if (tc.m_skip && !p->no_skip)\n            skip_me = true;\n\n" + focus_check)
PY
