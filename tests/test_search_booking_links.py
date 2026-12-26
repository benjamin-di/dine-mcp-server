"""Search and detail responses can contain different reservation links for a place."""

import time
from dataclasses import replace

import pytest
from conftest import FakePlaces, FakeProvider, soon

from dine_mcp.places import Place
from dine_mcp.state import PLACE_TTL

SEARCH = Place(
    "ChIJ_synthetic_booking_000",
    "Example Grill",
    reservation_links=(("https://www.sevenrooms.com/reservations/searchref", "SevenRooms"),),
)
DETAIL = replace(SEARCH, reservation_links=(), address="Example Square", time_zone="Asia/Singapore")
DETAIL_LINK = ("https://www.sevenrooms.com/reservations/detailref", "SevenRooms")


class SearchPlaces(FakePlaces):
    async def search(self, text, limit):
        return [SEARCH]


@pytest.mark.parametrize(("detail_links", "expected"), [((), "19:15"), ((DETAIL_LINK,), "20:00")])
async def test_booking_times_do_not_depend_on_a_prior_search(make_app, detail_links, expected):
    day = soon(2).isoformat()
    provider = FakeProvider("sevenrooms", venues={"searchref": {day: ["19:15"]}, "detailref": {day: ["20:00"]}})
    places = SearchPlaces([replace(DETAIL, reservation_links=detail_links)])
    app = make_app(places, {"sevenrooms": provider})
    ids = set()
    for _ in range(2):
        match = await app.service.find_venue("local", name=SEARCH.name, country="SG")
        (venue,) = match["venues"]
        ids.add(venue["venue_id"])
        assert venue["address"] == DETAIL.address
        checked = await app.service.check_availability("local", [venue["venue_id"]], day)
        (result,) = checked["results"]
        assert result["status"] == "ok"
        assert [s["start"][11:16] for s in result["slots"]] == [expected]
    assert len(ids) == 1
    assert places.calls == [f"get:{SEARCH.place_id}"]


async def test_search_supplement_expires_with_original_details(make_app):
    places = SearchPlaces([replace(DETAIL, reservation_links=(DETAIL_LINK,))])
    app = make_app(places)
    fetched = time.time() - PLACE_TTL + 60
    app.store.cache_place(DETAIL.place_id, DETAIL.to_cache(), fetched_at=fetched)
    first = await app.service.find_venue("local", name=SEARCH.name)
    (venue,) = first["venues"]
    assert venue["channels"][0]["ref"] == "searchref"
    assert app.store.place_fetched_at(DETAIL.place_id) == fetched
    assert app.store.get_venue(venue["venue_id"])["channels"][0]["expires_at"] == fetched + PLACE_TTL
    assert not places.calls
    app.store.cache_place(DETAIL.place_id, app.store.cached_place(DETAIL.place_id), fetched_at=fetched - 120)
    fresh = await app.service.find_venue("local", name=SEARCH.name)
    assert fresh["venues"][0]["venue_id"] == venue["venue_id"]
    assert [c["ref"] for c in fresh["venues"][0]["channels"]] == ["detailref"]
    assert places.calls == [f"get:{DETAIL.place_id}"]


async def test_different_detail_id_cannot_receive_the_search_link(make_app):
    class MismatchedPlaces(SearchPlaces):
        async def get(self, place_id):
            return replace(DETAIL, place_id="ChIJ_synthetic_other_00000")

    app = make_app(MismatchedPlaces())
    result = await app.service.find_venue("local", name=SEARCH.name)
    assert not result["venues"]
    assert result["candidates"][0]["google_place_id"] == SEARCH.place_id
    assert not app.store.venue_for_alias("sevenrooms:searchref")


@pytest.mark.parametrize("late_details", [None, DETAIL])
async def test_late_lookup_keeps_details_already_published(make_app, late_details):
    # Another client fills the shared cache while the first detail lookup is in flight.
    fresh = replace(DETAIL, reservation_links=(DETAIL_LINK,))
    fetched = time.time() - 5

    class LatePlaces(SearchPlaces):
        async def get(self, place_id):
            app.store.cache_place(place_id, fresh.to_cache(), fetched_at=fetched)
            return late_details

    app = make_app(LatePlaces())
    result = await app.service.find_venue("local", name=SEARCH.name)
    (venue,) = result["venues"]
    assert [c["ref"] for c in venue["channels"]] == ["detailref"]
    assert app.store.place_fetched_at(DETAIL.place_id) == fetched
    assert not app.store.venue_for_alias("sevenrooms:searchref")
