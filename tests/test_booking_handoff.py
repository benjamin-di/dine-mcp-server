"""Offline regressions: exact-slot booking links, how a result can be booked, and booking signals."""

from __future__ import annotations

import dataclasses
import json
from datetime import datetime, time
from zoneinfo import ZoneInfo

import httpx
import pytest
from conftest import FakeProvider, soon
from test_providers import Router, bound, fixture

from dine_mcp import text
from dine_mcp.models import BookingLink, ProviderVenue, ProviderVenueRef, Slot, SlotKind, VenueResult, VenueStatus
from dine_mcp.providers.base import Observation, Window


def saved(app, provider: str, ref: str) -> str:
    return app.store.save_venue({"channels": [{"kind": provider, "ref": ref}]}, [f"{provider}:{ref}"])


async def test_each_slot_links_to_its_own_time(make_app):
    day = soon(2)
    provider = FakeProvider("sevenrooms", venues={"examplegrill": {day.isoformat(): ["18:00", "20:45"]}})
    app = make_app(None, {"sevenrooms": provider})
    result = await app.service.check_availability("local", [saved(app, "sevenrooms", "examplegrill")], day.isoformat())
    venue = result["results"][0]
    assert venue["booking_link"]["url"].endswith("start_time=17:00")
    urls = [slot["booking_link"]["url"] for slot in venue["slots"]]
    assert urls == [
        f"https://www.sevenrooms.com/explore/examplegrill/reservations/create/search/"
        f"?date={day}&party_size=2&start_time={hhmm}"
        for hhmm in ("18:00", "20:45")
    ]
    assert venue["slots"][0]["booking_link"]["prefills"] == ["date", "party_size", "time"]
    assert venue["bookable_via"] == "link"
    assert "each slot's own link, at its time, is in the structured result" in text.availability(result)
    again = await app.service.check_availability("local", [saved(app, "sevenrooms", "examplegrill")], day.isoformat())
    assert again["results"][0]["served_from"] == "cache"
    assert [slot["booking_link"]["url"] for slot in again["results"][0]["slots"]] == urls


async def test_overnight_slot_links_to_its_own_date(make_app):
    day = soon(2)
    after_midnight = soon(3)
    provider = FakeProvider("tablecheck", venues={"example-bar": {after_midnight.isoformat(): ["00:30"]}})
    app = make_app(None, {"tablecheck": provider})
    result = await app.service.check_availability(
        "local", [saved(app, "tablecheck", "example-bar")], day.isoformat(), time_from="22:00", time_to="01:00"
    )
    slot = result["results"][0]["slots"][0]
    assert slot["start"].startswith(after_midnight.isoformat())
    assert (
        f"start_date={after_midnight}" in slot["booking_link"]["url"]
        and "start_time=00:30" in slot["booking_link"]["url"]
    )


async def test_links_without_a_time_are_not_copied_onto_slots(make_app, monkeypatch):
    day = soon(2)
    provider = FakeProvider("sevenrooms", venues={"spot": {day.isoformat(): ["19:00"]}})
    monkeypatch.setattr(provider, "booking_link", lambda venue, *_: BookingLink("https://www.sevenrooms.com/x", ()))
    app = make_app(None, {"sevenrooms": provider})
    result = await app.service.check_availability("local", [saved(app, "sevenrooms", "spot")], day.isoformat())
    venue = result["results"][0]
    assert venue["slots"] and venue["slots"][0]["booking_link"] is None and venue["booking_link"]


async def test_a_failing_slot_link_keeps_the_slot(make_app, monkeypatch):
    day = soon(2)
    provider = FakeProvider("sevenrooms", venues={"examplegrill": {day.isoformat(): ["19:00"]}})
    original = provider.booking_link

    def no_time(venue, on, at, party):
        if at is not None and at != time(17):
            raise ValueError("synthetic adapter failure")
        return original(venue, on, at, party)

    monkeypatch.setattr(provider, "booking_link", no_time)
    app = make_app(None, {"sevenrooms": provider})
    result = await app.service.check_availability("local", [saved(app, "sevenrooms", "examplegrill")], day.isoformat())
    venue = result["results"][0]
    assert venue["status"] == "ok" and venue["slots"][0]["booking_link"] is None


@pytest.mark.parametrize(
    ("status", "link", "contact", "expected"),
    [
        (VenueStatus.OK, True, "+852 2555 0000", "link"),
        (VenueStatus.CONTACT_ONLY, False, "+852 2555 0000; https://example.com/", "phone"),
        (VenueStatus.PARTY_TOO_LARGE, True, "(852) 2555-0000", "phone"),
        (VenueStatus.PARTY_TOO_SMALL, True, "https://example.com/booking/2024", "contact"),
        (VenueStatus.UNSUPPORTED, True, None, "link"),
        (VenueStatus.CONTACT_ONLY, False, None, None),
        (VenueStatus.PARTY_TOO_LARGE, True, None, None),
    ],
)
def test_bookable_via(status, link, contact, expected):
    result = VenueResult(
        "v_x",
        "X",
        "sevenrooms",
        status,
        booking_link=BookingLink("https://www.sevenrooms.com/reservations/x") if link else None,
        contact=contact,
    )
    assert result.to_dict()["bookable_via"] == expected


def test_text_offers_the_contact_when_the_page_cannot_take_the_booking():
    result = VenueResult(
        "v_x",
        "X",
        "sevenrooms",
        VenueStatus.PARTY_TOO_LARGE,
        booking_link=BookingLink("https://www.sevenrooms.com/reservations/x"),
        contact="+852 2555 0000",
    )
    query = {"party_size": 12, "date_from": "2030-01-08", "date_to": "2030-01-08"}
    line = text.availability(
        {"query": {**query, "time_from": "17:00", "time_to": "22:30"}, "results": [result.to_dict()]}
    )
    assert "Contact: +852 2555 0000" in line and "Book:" not in line
    no_contact = dataclasses.replace(result, contact=None).to_dict()
    line = text.availability({"query": {**query, "time_from": "17:00", "time_to": "22:30"}, "results": [no_contact]})
    assert "Book:" not in line and "Venue page (cannot take this booking): https://www.sevenrooms.com/" in line


async def test_sevenrooms_reads_the_venue_bot_check(tmp_path):
    def venue_info(flags: dict) -> httpx.Response:
        data = json.loads(fixture("sevenrooms/venue_info.json"))
        data["data"]["venue_info"].update(flags.get("venue_info", {}))
        data["data"]["widget_settings"].update(flags.get("widget_settings", {}))
        return httpx.Response(200, json=data)

    cases = [
        ({}, None),
        ({"venue_info": {"invisible_recaptcha_enabled": False}, "widget_settings": {"recaptchaOn": False}}, False),
        ({"venue_info": {"invisible_recaptcha_enabled": True}, "widget_settings": {"recaptchaOn": False}}, True),
        ({"venue_info": {"invisible_recaptcha_enabled": False}, "widget_settings": {"recaptchaOn": True}}, True),
        ({"venue_info": {"invisible_recaptcha_enabled": "yes"}, "widget_settings": {"recaptchaOn": False}}, None),
    ]
    for index, (flags, expected) in enumerate(cases):
        router = Router({("GET", "/api-yoa/dining/venue_info"): venue_info(flags)})
        provider = bound("sevenrooms", router, tmp_path / str(index))
        venue = await provider.get_venue(ProviderVenueRef("sevenrooms", "examplegrill"), "alex")
        assert venue.bot_check is expected, flags


class Signals(FakeProvider):
    """Venues with card-free, card-only and bot-checked slots."""

    cards: dict[str, list[bool | None]] | None = None
    bots: dict[str, bool] | None = None

    async def get_venue(self, ref: ProviderVenueRef, person: str) -> ProviderVenue:
        venue = await super().get_venue(ref, person)
        return ProviderVenue(venue.ref, venue.name, time_zone=venue.time_zone, bot_check=(self.bots or {}).get(ref.ref))

    async def availability(self, venue: ProviderVenue, window: Window, person: str) -> Observation:
        self.calls.append(f"avail:{venue.ref.ref}")
        tz = ZoneInfo("Asia/Singapore")
        slots = [
            Slot(
                datetime.combine(window.dates[0], time(18 + n), tzinfo=tz).isoformat(),
                window.party_size,
                SlotKind.BOOKABLE,
                requires_card=card,
            )
            for n, card in enumerate((self.cards or {}).get(venue.ref.ref, []))
        ]
        return Observation(VenueStatus.NONE_AVAILABLE, slots, [d.isoformat() for d in window.dates])


async def test_status_counts_booking_signals_per_venue_without_people(make_app):
    day = soon(2).isoformat()
    refs = ("free", "mixed", "cardonly", "botted", "unsaid", "empty")
    provider = Signals("sevenrooms", venues={ref: {} for ref in refs})
    provider.cards = {
        "free": [False],
        "mixed": [True, False],
        "cardonly": [True, True],
        "botted": [False],
        "unsaid": [None, None],  # like TableCheck and ResDiary, which never say
    }
    provider.bots = {"botted": True, "free": False}
    app = make_app(None, {"sevenrooms": provider})
    ids = [saved(app, "sevenrooms", ref) for ref in refs]
    await app.service.check_availability("alex", ids[:5], day)
    await app.service.check_availability("bob", ids[:5], day)  # served from cache: not counted twice
    await app.service.check_availability("bob", ids[1:], soon(3).isoformat())  # a new live look at the same venues
    status = app.service.status(app.transports)
    signals = status["booking_signals"]
    counts = {"venues": 5, "card_free": 3, "card_only": 1, "card_unknown": 1, "bot_check": 1, "bot_check_unknown": 3}
    assert signals == {"window_days": 90, "providers": {"sevenrooms": counts}}
    days = [row[0] for row in app.store._db.execute("SELECT seen_day FROM booking_signals")]
    assert len(days) == 5 and all(len(day) == 10 for day in days)  # a UTC day, never a time
    assert "alex" not in json.dumps(signals) and "bob" not in json.dumps(signals)
    line = "sevenrooms: 5 venues, 3 with card-free slots, 1 card only (1 unknown), 1 with a bot check (3 unknown)"
    assert line in text.status(status)


def test_booking_signals_expire_after_the_window(make_app):
    app = make_app()
    app.store.note_booking_signal("sevenrooms", "fresh", card_free=True, card_only=False, bot_check=False)
    app.store._db.execute("INSERT INTO booking_signals VALUES ('sevenrooms','old',1,0,0,'2000-01-01')")
    assert app.store.booking_signals()["sevenrooms"]["venues"] == 1  # outside the window is never counted
    app.store.prune()
    assert [row[0] for row in app.store._db.execute("SELECT ref FROM booking_signals")] == ["fresh"]
