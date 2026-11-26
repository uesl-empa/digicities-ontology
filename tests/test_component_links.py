"""What a flow carries is a component link: it reaches linksComponent.

A linksComponent sub-property links two things connected in the real world. A
flow physically carries its energy carrier, so carriesEnergyCarrier must be one;
otherwise link-following code cannot reach a flow's carrier, and data that
states carriesEnergyCarrier is written with the generic linksComponent.
"""

import sys
from pathlib import Path

import rdflib
from rdflib.namespace import RDFS

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from build_core import load_all  # noqa: E402  the core and its modules
DICI = rdflib.Namespace("https://digicities.info/ontology#")


def _reaches(g: rdflib.Graph, prop, root) -> bool:
    return root in set(g.transitive_objects(prop, RDFS.subPropertyOf))


def test_what_a_flow_carries_is_a_component_link():
    g = load_all()
    for prop in (DICI.carriesResource, DICI.carriesEnergyCarrier):
        assert _reaches(g, prop, DICI.linksComponent), f"{prop} is not under linksComponent"
