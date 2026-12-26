"""The data model: closed, validated dataclasses shared by providers, resolver and service.

Times are ISO 8601 with the venue's offset; dates are the venue's local dates. ``to_dict`` gives the
JSON shape tools return (open: clients must ignore keys they do not know).
"""

from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from enum import StrEnum
from typing import Any

PHONE = re.compile(r"\+?\(?\d[\d\s().-]{6,}")  # one contact entry that is only a phone number


class AccessMode(StrEnum):
    PUBLIC = "public"  # availability from the guest widget without an account
    SIGNED_IN = "signed_in"  # availability needs the person's own diner account
    LISTING = "listing"  # venue facts and a booking link; no availability
    DIRECTORY = "directory"  # no booking system: contact channel only


class Maturity(StrEnum):
    EXPERIMENTAL = "experimental"
    BETA = "beta"
    STABLE = "stable"


class SlotKind(StrEnum):
    BOOKABLE = "bookable"
    REQUEST = "request"
    WAITLIST = "waitlist"


class VenueStatus(StrEnum):
    OK = "ok"
    NONE_AVAILABLE = "none_available"
    NOT_YET_OPEN = "not_yet_open"
    PARTY_TOO_SMALL = "party_too_small"
    PARTY_TOO_LARGE = "party_too_large"
    CLOSED = "closed"
    CONTACT_ONLY = "contact_only"
    NOT_CONNECTED = "not_connected"
    BLOCKED = "blocked"
    RATE_LIMITED = "rate_limited"
    UNAVAILABLE = "unavailable"
    UNSUPPORTED = "unsupported"
    UNKNOWN_VENUE = "unknown_venue"
    SKIPPED_DEADLINE = "skipped_deadline"


@dataclass(frozen=True)
class ProviderVenueRef:
    """A venue on one provider: the provider key and the provider's own id for it."""

    provider: str
    ref: str

    @property
    def alias(self) -> str:
        return f"{self.provider}:{self.ref}"


@dataclass(frozen=True)
class Money:
    minor: int  # in the currency's minor unit (cents); JPY has none, so yen
    currency: str
    display: str

    def to_dict(self) -> dict[str, Any]:
        return {"minor": self.minor, "currency": self.currency, "display": self.display}


@dataclass(frozen=True)
class BookingLink:
    url: str
    prefills: tuple[str, ...] = ()  # which of "date", "time", "party_size" the link carries

    def to_dict(self) -> dict[str, Any]:
        return {"url": self.url, "prefills": list(self.prefills)}


@dataclass(frozen=True)
class Slot:
    start: str  # ISO 8601 with the venue's offset
    party_size: int
    kind: SlotKind = SlotKind.BOOKABLE
    area: str | None = None
    experience: str | None = None
    price: Money | None = None
    requires_card: bool | None = None
    booking_link: BookingLink | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "start": self.start,
            "party_size": self.party_size,
            "kind": self.kind.value,
            "area": self.area,
            "experience": self.experience,
            "price": self.price.to_dict() if self.price else None,
            "requires_card": self.requires_card,
            "booking_link": self.booking_link.to_dict() if self.booking_link else None,
        }


@dataclass(frozen=True)
class BookingRules:
    """What the provider publishes about booking; every field may be unknown (None)."""

    window_days: int | None = None
    release_time: str | None = None  # local HH:MM when new dates open
    min_party: int | None = None
    max_party: int | None = None
    requires_card: bool | None = None
    cancellation: str | None = None
    source: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


@dataclass(frozen=True)
class ProviderVenue:
    """A venue as one provider describes it (no Google data)."""

    ref: ProviderVenueRef
    name: str
    time_zone: str | None = None
    country: str | None = None
    locality: str | None = None
    address: str | None = None
    rules: BookingRules = field(default_factory=BookingRules)
    experiences: tuple[str, ...] = ()
    booking_url: str | None = None
    currency: str | None = None
    bot_check: bool | None = None  # the provider's booking page asks for a reCAPTCHA (None: unknown)
    extra: dict[str, Any] = field(default_factory=dict, compare=False)  # provider-specific ids (e.g. shop id)


@dataclass(frozen=True)
class Channel:
    """One way to book: a provider (with its ref) or a contact channel (phone, messaging, website)."""

    kind: str  # a provider key, or "phone" / "messaging" / "website"
    access_mode: AccessMode
    ref: str | None = None
    url: str | None = None
    text: str | None = None  # phone number or contact text
    source: str | None = None  # where this channel came from: "google", "provider", "curated", "link"
    verified: bool = False  # a booking page on the provider's own host

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "access_mode": self.access_mode.value,
            "ref": self.ref,
            "url": self.url,
            "text": self.text,
            "source": self.source,
            "verified": self.verified,
        }


def closest_bookable(slots: list[Slot], preferred: time, window_start: time) -> Slot | None:
    """Compare local clocks on the same service day, including the part after midnight."""

    def offset(at: time) -> datetime:
        return datetime.combine(date.min, at) + timedelta(days=int(at < window_start))

    target = offset(preferred)
    # Results are chronological. A tie keeps the earliest observation in slot order.
    return min(
        (s for s in slots if s.kind == SlotKind.BOOKABLE),
        key=lambda s: abs(offset(datetime.fromisoformat(s.start).time()) - target),
        default=None,
    )


def spread_per_day(slots: list[Slot], limit: int, preferred_index: int | None = None) -> list[Slot]:
    """At most ``limit`` slots per calendar day, spread evenly from the day's first to its last.

    Keeping only the earliest slots would hide the later part of the requested window.
    """
    by_day: dict[str, list[int]] = {}
    for index, slot in enumerate(slots):
        by_day.setdefault(slot.start[:10], []).append(index)
    chosen: set[int] = set()
    for indexes in by_day.values():
        count = len(indexes)
        if count <= limit:
            chosen.update(indexes)
            continue
        if limit <= 0:
            continue
        sample = [indexes[0]] if limit == 1 else [indexes[round(n * (count - 1) / (limit - 1))] for n in range(limit)]
        if preferred_index is not None and preferred_index in indexes and preferred_index not in sample:
            # Keep both ends of the window when the budget permits.
            candidates = sample[1:-1] if limit > 2 else sample
            sample.remove(min(candidates, key=lambda i: abs(i - preferred_index)))
            sample.append(preferred_index)
        chosen.update(sample)
    return [slot for index, slot in enumerate(slots) if index in chosen]


@dataclass
class VenueResult:
    """Availability of one venue through one channel."""

    venue_id: str
    venue_name: str
    channel: str
    status: VenueStatus
    time_zone: str | None = None
    slots: list[Slot] = field(default_factory=list)
    dates_checked: list[str] = field(default_factory=list)
    dates_not_checked: list[str] = field(default_factory=list)
    observed_at: str | None = None
    served_from: str | None = None  # "live" or "cache"
    booking_link: BookingLink | None = None
    opens_at: str | None = None  # not_yet_open: when the requested dates open, if known
    min_party: int | None = None  # party_too_small
    max_party: int | None = None  # party_too_large
    contact: str | None = None  # contact_only / party_too_large: phone or website
    note: str | None = None

    def bookable_via(self) -> str | None:
        """How the person books: the booking page ("link"), by phone, or through another contact."""
        offline = self.status in (VenueStatus.CONTACT_ONLY, VenueStatus.PARTY_TOO_SMALL, VenueStatus.PARTY_TOO_LARGE)
        if self.booking_link and not offline:
            return "link"
        if self.contact:
            parts = (part.strip() for part in self.contact.split(";"))
            return "phone" if any(PHONE.fullmatch(part) for part in parts) else "contact"
        return None  # the page cannot take this booking and no contact is known

    def to_dict(
        self, *, max_slots_per_day: int | None = None, preferred_time: time | None = None, window_start: time = time.min
    ) -> dict[str, Any]:
        slots = self.slots
        preferred = closest_bookable(slots, preferred_time, window_start) if preferred_time is not None else None
        omitted = 0
        if max_slots_per_day is not None:
            kept = spread_per_day(slots, max_slots_per_day, slots.index(preferred) if preferred else None)
            omitted = len(slots) - len(kept)
            slots = kept
        return {
            "venue_id": self.venue_id,
            "venue_name": self.venue_name,
            "channel": self.channel,
            "status": self.status.value,
            "time_zone": self.time_zone,
            "slots": [slot.to_dict() for slot in slots],
            "slots_omitted": omitted,
            **(
                {"preferred_slot_index": slots.index(preferred) if preferred is not None and slots else None}
                if preferred_time is not None
                else {}
            ),
            "coverage": {"dates_checked": self.dates_checked, "dates_not_checked": self.dates_not_checked},
            "observed_at": self.observed_at,
            "served_from": self.served_from,
            "booking_link": self.booking_link.to_dict() if self.booking_link else None,
            "bookable_via": self.bookable_via(),
            "opens_at": self.opens_at,
            "min_party": self.min_party,
            "max_party": self.max_party,
            "contact": self.contact,
            "note": self.note,
        }
