"""Clubs, by OpenFlight's names, and the four types numbers are checked in. The putter is only ours."""

DRIVER, WOODS, IRONS, WEDGES = "driver", "woods", "irons", "wedges"
CLUB_TYPES = (DRIVER, WOODS, IRONS, WEDGES)
PUTTER = "putter"
"""OpenFlight doesn't have one. Picking it is putting mode: the cameras measure the putt alone."""

CLUBS: dict[str, str] = {
    "driver": DRIVER,
    **{c: WOODS for c in ("3-wood", "5-wood", "7-wood")},
    **{c: WOODS for c in ("3-hybrid", "5-hybrid", "7-hybrid", "9-hybrid")},
    **{f"{n}-iron": IRONS for n in range(2, 10)},
    **{c: WEDGES for c in ("pw", "gw", "sw", "lw")},
    PUTTER: PUTTER,
}


def club_type(club: str | None) -> str | None:
    """None for a club nobody picked: nothing is ever shown on trial evidence for it."""
    return CLUBS.get(club or "")
