"""Tests for keeping logged events out of the future."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from xirtun.llm.base import LLMResponse
from xirtun.llm.fake import FakeLLM
from xirtun.pipeline.exercise import structure_exercise
from xirtun.pipeline.structure import structure_meal
from xirtun.pipeline.symptom import structure_symptom
from xirtun.pipeline.timing import not_in_future

TZ = ZoneInfo("Europe/Ljubljana")
NIGHT = datetime(2026, 12, 28, 2, 0, tzinfo=TZ)


@pytest.mark.parametrize("given, expected", [
    ("2026-12-28T19:00:00+01:00", "2026-12-27T19:00:00+01:00"),   # the reported bug
    ("2026-12-28T19:00:00", "2026-12-27T19:00:00"),               # no offset given
    ("2026-12-29T19:00:00+01:00", "2026-12-27T19:00:00+01:00"),   # two days out
    ("2026-12-27T19:00:00+01:00", "2026-12-27T19:00:00+01:00"),   # already right
    ("2026-12-28T01:30:00+01:00", "2026-12-28T01:30:00+01:00"),   # earlier tonight
    ("2026-12-28T02:15:00+01:00", "2026-12-28T02:15:00+01:00"),   # a rounded "now"
    ("2026-12-28T01:55:00+00:00", "2026-12-28T01:55:00+01:00"),   # only the offset is off
    (None, None),
    ("not a date", "not a date"),
])
def test_not_in_future(given, expected):
    assert not_in_future(given, NIGHT) == expected


@pytest.mark.parametrize("structure, key", [
    (structure_meal, "meals"), (structure_symptom, "symptoms"), (structure_exercise, "exercises"),
])
def test_every_log_type_moves_a_future_time_to_the_previous_day(structure, key):
    entry = {"occurred_at": "2026-12-28T19:00:00+01:00", "items": []}
    llm = FakeLLM([LLMResponse(data={"needs_clarification": False, key: [entry]})])
    out = structure(llm, "at 7pm ...", now=NIGHT)
    assert out[key][0]["occurred_at"] == "2026-12-27T19:00:00+01:00"
