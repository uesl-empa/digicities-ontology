"""Every property's owl:inverseOf partner is its own.

When two properties share an inverse, inference makes them imply each other:
`locationOf` used to be the inverse of both `hasLocation` and `locatedIn`, so
`hasLocation(a, b)` gave `locationOf(b, a)` and then `locatedIn(a, b)`. Choosing
one of the two predicates then meant nothing once a reasoner had run.
"""

import sys
from collections import defaultdict
from pathlib import Path

import rdflib
from rdflib.namespace import OWL

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from build_core import load_all  # noqa: E402  the core and its modules
DICI = rdflib.Namespace("https://digicities.info/ontology#")


def _partners(g: rdflib.Graph) -> dict:
    partners = defaultdict(set)
    for a, b in g.subject_objects(OWL.inverseOf):
        partners[a].add(b)
        partners[b].add(a)
    return partners


def test_no_property_shares_an_inverse():
    g = load_all()
    shared = {p: sorted(q) for p, q in _partners(g).items() if len(q) > 1}
    assert not shared, f"properties sharing an inverse partner: {shared}"


def test_located_in_and_has_location_have_distinct_inverses():
    g = load_all()
    partners = _partners(g)
    assert partners[DICI.locatedIn] == {DICI.locationContains}
    assert partners[DICI.hasLocation] == {DICI.locationOf}
