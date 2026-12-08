"""Record types the report functions hand back."""

from collections import namedtuple

AnswerCount = namedtuple("AnswerCount", "label responses")

CrosstabCell = namedtuple("CrosstabCell", "row_label column_label responses")

TopAnswer = namedtuple("TopAnswer", "label responses share")
