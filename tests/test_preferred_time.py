"""Preferred time selection across the MCP, Python and text boundaries."""

import json
from datetime import time
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import FakeProvider, soon
from fastmcp import Client
from test_booking_handoff import saved

from dine_mcp import cli, text
from dine_mcp.errors import DineError
from dine_mcp.models import BookingLink, Slot, SlotKind, VenueResult, VenueStatus
from dine_mcp.server import create_server

TIMES = ["19:00", "19:15", "19:30", "19:45", "20:00", "20:15", "20:30", "20:45"]


async def test_preference_recovers_omitted_match_and_hands_off_same_slot(make_app):
    day = soon(2).isoformat()
    provider = FakeProvider("sevenrooms", venues={"examplegrill": {day: TIMES}})
    app = make_app(None, {"sevenrooms": provider})
    vid = saved(app, "sevenrooms", "examplegrill")
    args = {"venue_ids": [vid], "date_from": day, "time_from": "19:00", "time_to": "21:00", "party_size": 4}
    async with Client(create_server(app, stdio=True)) as client:
        default = await client.call_tool("dine_check_availability", args)
        row = default.structured_content["results"][0]
        assert row["slots_omitted"] == 2 and "19:30" not in [s["start"][11:16] for s in row["slots"]]
        assert "preferred_slot_index" not in row and "preferred_time" not in default.structured_content["query"]
        calls = provider.calls.copy()
        for mode, count in [("concise", 6), ("detailed", 8)]:
            reply = await client.call_tool(
                "dine_check_availability", {**args, "preferred_time": "19:30", "response_format": mode}
            )
            row = reply.structured_content["results"][0]
            assert reply.structured_content["query"]["preferred_time"] == "19:30"
            assert len(row["slots"]) == count and row["slots_omitted"] == 8 - count
            slot = row["slots"][row["preferred_slot_index"]]
            assert slot["start"][11:16] == "19:30"
            url = slot["booking_link"]["url"]
            assert parse_qs(urlsplit(url).query) == {"date": [day], "party_size": ["4"], "start_time": ["19:30"]}
            assert row["booking_link"]["url"].endswith("start_time=19:00")
            assert url in reply.content[0].text and row["booking_link"]["url"] not in reply.content[0].text
            assert row["served_from"] == "cache" and provider.calls == calls
        invalid = await client.call_tool(
            "dine_check_availability", {**args, "preferred_time": "21:01"}, raise_on_error=False
        )
        assert invalid.is_error and json.loads(invalid.content[0].text)["error"]["code"] == "invalid_argument"
        assert provider.calls == calls


async def test_generic_text_link_is_not_a_window_start_disguised_as_a_slot(make_app):
    day = soon(1).isoformat()
    provider = FakeProvider("resdiary", venues={"Synthetic/123": {day: ["19:45"]}})
    app = make_app(None, {"resdiary": provider})
    vid = saved(app, "resdiary", "Synthetic/123")
    result = await app.service.check_availability("local", [vid], day, time_from="19:00", party_size=4)
    line = text.availability(result)
    assert "time=19:45" in line and "time=19:00" not in line and "partySize=4" in line


async def test_nearest_across_midnight_keeps_service_window_and_actual_date(make_app):
    day, following = soon(1).isoformat(), soon(2).isoformat()
    provider = FakeProvider("tablecheck", venues={"spot": {day: ["22:15", "23:55"], following: ["00:30"]}})
    app = make_app(None, {"tablecheck": provider})
    vid = saved(app, "tablecheck", "spot")
    for preferred, expected, date in [("00:05", "23:55", day), ("00:20", "00:30", following)]:
        result = await app.service.check_availability(
            "local", [vid], day, time_from="22:00", time_to="01:00", preferred_time=preferred
        )
        row = result["results"][0]
        assert row["slots"][row["preferred_slot_index"]]["start"].startswith(f"{date}T{expected}")
        line = text.availability(result)
        assert f"start_date={date}" in line and f"start_time={expected}" in line


@pytest.mark.parametrize("preferred", ["7:30", "24:00", "19:30:00", "", "16:59", "23:00"])
async def test_invalid_preference_fails_before_lookup(make_app, preferred):
    with pytest.raises(DineError) as exc:
        await make_app().service.check_availability(
            "local", ["v_unknown"], soon().isoformat(), preferred_time=preferred
        )
    assert exc.value.code == "invalid_argument"


def test_only_bookable_slots_compete_and_equal_distances_choose_earlier():
    result = VenueResult(
        "v_x",
        "Example",
        "sevenrooms",
        VenueStatus.OK,
        slots=[
            Slot("2027-01-01T19:15:00+08:00", 4),
            Slot("2027-01-01T19:30:00+08:00", 4, SlotKind.REQUEST),
            Slot("2027-01-01T19:45:00+08:00", 4),
        ],
    )
    assert result.to_dict(preferred_time=time(19, 30))["preferred_slot_index"] == 0
    result.slots = [result.slots[1]]
    assert result.to_dict(preferred_time=time(19, 30))["preferred_slot_index"] is None


def test_missing_slot_link_keeps_venue_fallback_honest():
    result = VenueResult(
        "v_x",
        "Example",
        "sevenrooms",
        VenueStatus.OK,
        slots=[Slot("2027-01-01T19:45:00+08:00", 4)],
        booking_link=BookingLink("https://www.example.com/"),
    )
    query = {
        "party_size": 4,
        "date_from": "2027-01-01",
        "date_to": "2027-01-01",
        "time_from": "19:00",
        "time_to": "21:00",
    }
    line = text.availability({"query": query, "results": [result.to_dict(preferred_time=time(19, 30))]})
    assert "Closest bookable time observed" in line and "19:45" in line
    assert "Venue page" in line and "https://www.example.com/" in line and "Book:" not in line


async def test_cli_prefers_exact_match_on_later_day_in_one_check(make_app, capsys):
    first, last = soon(2).isoformat(), soon(3).isoformat()
    provider = FakeProvider("sevenrooms", venues={"examplegrill": {first: ["19:15"], last: TIMES}})
    app = make_app(None, {"sevenrooms": provider})
    vid = saved(app, "sevenrooms", "examplegrill")
    args = cli._command_parser().parse_args(["check", vid, "--date", first, "--to", last, "--preferred-time", "19:30"])
    assert await cli._reads(app, args) == 0
    row = json.loads(capsys.readouterr().out)["results"][0]
    assert row["slots"][row["preferred_slot_index"]]["start"].startswith(f"{last}T19:30")
    assert len(row["slots"]) == 7
    assert [call for call in provider.calls if call.startswith("avail:")] == ["avail:examplegrill:2"]
