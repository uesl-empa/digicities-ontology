"""The whole ontology in one file is exactly its parts.

``dici_onto_all.ttl`` and ``dici_onto_all.owl`` are for people who want to look
at the core and every module in one go, in an editor or a viewer. They are
built, never edited: these tests fail when either drifts from the core and the
modules, or when the two formats stop saying the same thing.
"""
import sys
from pathlib import Path

import rdflib
from rdflib import OWL, RDF
from rdflib.compare import isomorphic

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
from build_core import (  # noqa: E402
    ALL_OWL, ALL_TTL, CORE_OWL, CORE_TTL, bundle, load_all, load_bundle,
)


def _headers(g):
    return set(g.subjects(RDF.type, OWL.Ontology))


def test_the_one_file_is_what_the_core_and_modules_make():
    committed = rdflib.Graph().parse(ALL_TTL, format="turtle")
    assert isomorphic(committed, load_bundle()), \
        "dici_onto_all.ttl is stale; run tools/build_core.py"


def test_both_formats_say_the_same():
    turtle = rdflib.Graph().parse(ALL_TTL, format="turtle")
    rdf_xml = rdflib.Graph().parse(ALL_OWL, format="xml")
    assert isomorphic(turtle, rdf_xml), "dici_onto_all.owl is stale; run tools/build_core.py"


def test_the_core_as_rdf_xml_says_what_the_core_says():
    turtle = rdflib.Graph().parse(CORE_TTL, format="turtle")
    rdf_xml = rdflib.Graph().parse(CORE_OWL, format="xml")
    assert isomorphic(turtle, rdf_xml), "core/dici_onto_core.owl is stale; run tools/build_core.py"


def test_it_holds_every_statement_of_the_parts_but_their_headers():
    # Unnamed nodes get new names on every read, so compare by structure.
    def without_headers(g):
        out = rdflib.Graph()
        for t in g:
            if t[0] not in _headers(g):
                out.add(t)
        return out
    assert isomorphic(without_headers(load_all()), without_headers(load_bundle()))


def test_it_is_one_ontology_that_imports_nothing():
    whole = load_bundle()
    assert len(_headers(whole)) == 1
    assert not list(whole.triples((None, OWL.imports, None)))


def test_parts_with_headers_of_their_own_make_one_header():
    """Invented data: two parts, each with a header, one importing the other."""
    ex = rdflib.Namespace("https://example.org/t#")
    first, second = rdflib.Graph(), rdflib.Graph()
    first.add((ex.base, RDF.type, OWL.Ontology))
    first.add((ex.base, OWL.versionInfo, rdflib.Literal("3.1.4")))
    first.add((ex.Pump, RDF.type, OWL.Class))
    second.add((ex.more, RDF.type, OWL.Ontology))
    second.add((ex.more, OWL.imports, ex.base))
    second.add((ex.Valve, RDF.type, OWL.Class))
    whole = bundle([first, second])
    assert len(_headers(whole)) == 1
    assert ex.base not in _headers(whole) and ex.more not in _headers(whole)
    assert set(whole.subjects(RDF.type, OWL.Class)) == {ex.Pump, ex.Valve}
    assert str(whole.value(next(iter(_headers(whole))), OWL.versionInfo)) == "3.1.4"
