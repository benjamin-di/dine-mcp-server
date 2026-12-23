"""Offline regressions: concise slot selection and provider-canonical venue refs."""

from __future__ import annotations

from conftest import FakePlaces, FakeProvider, soon

from dine_mcp.models import ProviderVenue, ProviderVenueRef, Slot, VenueResult, VenueStatus
from dine_mcp.places import Place

PLACE_ID = "ChIJ_synthetic_case_000000"


def result(starts: list[str]) -> VenueResult:
    return VenueResult(
        venue_id="v_synthetic",
        venue_name="Synthetic",
        channel="sevenrooms",
        status=VenueStatus.OK,
        slots=[Slot(start, 2) for start in starts],
    )


def test_concise_slots_span_the_requested_window():
    starts = [f"2030-01-08T{18 + n // 4:02d}:{(n % 4) * 15:02d}+08:00" for n in range(15)]  # 18:00-21:30
    data = result(starts).to_dict(max_slots_per_day=6)
    kept = [slot["start"][11:16] for slot in data["slots"]]
    assert len(kept) == 6 and data["slots_omitted"] == 9
    assert kept[0] == "18:00" and kept[-1] == "21:30"
    assert kept == sorted(kept) and len(set(kept)) == 6


def test_concise_slots_keep_everything_within_the_limit():
    starts = ["2030-01-08T18:00+08:00", "2030-01-08T19:00+08:00", "2030-01-09T18:00+08:00"]
    data = result(starts).to_dict(max_slots_per_day=2)
    assert [slot["start"] for slot in data["slots"]] == starts and data["slots_omitted"] == 0


class CanonicalCase(FakeProvider):
    """Answers for a mixed-case ref with the provider's own lower-case ref, like SevenRooms."""

    async def get_venue(self, ref: ProviderVenueRef, person: str) -> ProviderVenue:
        venue = await super().get_venue(ProviderVenueRef(ref.provider, ref.ref.lower()), person)
        self.calls[-1] = f"venue:{ref.ref}"
        return venue


async def test_venue_metadata_is_reused_for_a_mixed_case_link(make_app):
    day = soon(2).isoformat()
    provider = CanonicalCase("sevenrooms", venues={"synthetic": {day: ["19:00"]}})
    link = "https://www.sevenrooms.com/reservations/SynThetic"
    app = make_app(
        FakePlaces([Place(PLACE_ID, "Synthetic", reservation_links=((link, "SevenRooms"),))]), {"sevenrooms": provider}
    )
    venue = (await app.service.find_venue("local", google_place_id=PLACE_ID))["venues"][0]["venue_id"]
    for _ in range(3):
        await app.service.check_availability("local", [venue], day)
    assert [c for c in provider.calls if c.startswith("venue:")] == ["venue:SynThetic"]
