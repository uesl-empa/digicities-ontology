"""A domain module builds on the core; the core never needs a module.

Since 0.10.0 the core names no domain, and each domain is a module beside it
(``modules/<name>/``, energy first). The split holds only if:

- the core stands alone: no triple of the core uses a module's term, so a
  workspace in another domain can load the core without any module;
- a module adds terms only: it declares nothing the core declares and changes
  no triple of the core (the build refuses a module that does);
- of a core term, a module states only what the core leaves open: an
  annotation the core does not give that term, such as the default unit of a
  general attribute (a flow rate is kW in energy, m3/s in water). Never a
  parent, a type or a second label, which would change what the term means;
- a module uses only its own terms and the core's, never another module's;
- a module says what it is: an ``owl:Ontology`` that imports the core.

Its terms stay in the ``dici_onto:`` namespace, so data written against core
0.9.0 or earlier reads the same with the core and the module loaded.
"""

import json
import os
import sys
from pathlib import Path

import pytest
import rdflib
from rdflib import OWL, RDF, URIRef

REPO_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
from build_core import BuildError, CORE_TTL, module_names, module_ttl  # noqa: E402

DICI = "https://digicities.info/ontology#"
CORE_IRI = URIRef("https://digicities.info/ontology")
PLATFORM = os.environ.get("DIGICITIES_PLATFORM_DIR")


def _terms(g: rdflib.Graph) -> set:
    """The terms ``g`` declares: the ones it gives a type."""
    return {s for s in g.subjects(RDF.type, None) if isinstance(s, URIRef) and str(s).startswith(DICI)}


def _used(g: rdflib.Graph) -> set:
    return {t for triple in g for t in triple if isinstance(t, URIRef) and str(t).startswith(DICI)}


CORE = rdflib.Graph().parse(CORE_TTL, format="turtle")
MODULES = {name: rdflib.Graph().parse(module_ttl(name), format="turtle") for name in module_names()}


def test_there_is_an_energy_module():
    assert "energy" in MODULES


@pytest.mark.parametrize("name", sorted(MODULES))
def test_the_core_uses_no_term_of_a_module(name):
    used = _used(CORE) & _terms(MODULES[name])
    assert not used, f"the core uses terms of module {name}: {sorted(map(str, used))[:10]}"


@pytest.mark.parametrize("name", sorted(MODULES))
def test_a_module_declares_nothing_the_core_declares(name):
    again = _terms(MODULES[name]) & _terms(CORE)
    assert not again, f"module {name} says something about core terms: {sorted(map(str, again))[:10]}"


@pytest.mark.parametrize("name", sorted(MODULES))
def test_a_module_states_of_a_core_term_only_what_the_core_leaves_open(name):
    annotations = set(CORE.subjects(RDF.type, OWL.AnnotationProperty))
    wrong = [(s, p) for s, p, _ in MODULES[name] if s in _terms(CORE)
             and (p not in annotations or (s, p, None) in CORE)]
    assert not wrong, f"module {name} changes what core terms mean: {wrong[:5]}"


@pytest.mark.parametrize("name", sorted(MODULES))
def test_a_module_uses_only_its_own_terms_and_the_cores(name):
    others = set().union(*(_terms(m) for n, m in MODULES.items() if n != name))
    known = _terms(CORE) | _terms(MODULES[name])
    foreign = (_used(MODULES[name]) - known) & others
    assert not foreign, f"module {name} uses another module's terms: {sorted(map(str, foreign))[:10]}"


@pytest.mark.parametrize("name", sorted(MODULES))
def test_a_module_is_an_ontology_that_imports_the_core(name):
    iri = URIRef(f"https://digicities.info/ontology/{name}")
    m = MODULES[name]
    assert (iri, RDF.type, OWL.Ontology) in m
    assert (iri, OWL.imports, CORE_IRI) in m
    assert list(m.objects(iri, rdflib.RDFS.label)), f"module {name} has no label"


@pytest.mark.skipif(not PLATFORM, reason="set DIGICITIES_PLATFORM_DIR to a digicities-platform checkout")
def test_the_build_refuses_a_module_that_changes_the_core(tmp_path):
    from build_core import build, build_module
    core = build(tmp_path / "core.ttl", PLATFORM)
    folder = tmp_path / "modules" / "garden"
    folder.mkdir(parents=True)
    (folder / "bare_garden.ttl").write_text(
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        "<https://digicities.info/ontology/garden> a owl:Ontology ;\n"
        "    owl:imports <https://digicities.info/ontology> .\n", encoding="utf-8")
    (folder / "garden_instructions.json").write_text(json.dumps({
        "version": 1, "workspace": None, "extension": "CORE_ONTOLOGY_MODIFICATION",
        "instructions": [
            {"op": "add_component", "name": "Hedge", "parent": "Location",
             "annotations": {"label": "Hedge", "comment": "A row of shrubs along a plot"}},
            {"op": "annotate", "name": "Location",
             "annotations": {"comment": "A place where hedges grow"}},
        ]}), encoding="utf-8")
    with pytest.raises(BuildError, match="changes the core"):
        build_module("garden", core, tmp_path / "garden.ttl", PLATFORM, folder=folder)


@pytest.mark.skipif(not PLATFORM, reason="set DIGICITIES_PLATFORM_DIR to a digicities-platform checkout")
def test_a_module_that_only_adds_terms_builds(tmp_path):
    from build_core import build, build_module
    core = build(tmp_path / "core.ttl", PLATFORM)
    folder = tmp_path / "modules" / "garden"
    folder.mkdir(parents=True)
    (folder / "bare_garden.ttl").write_text(
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        "<https://digicities.info/ontology/garden> a owl:Ontology ;\n"
        "    owl:imports <https://digicities.info/ontology> .\n", encoding="utf-8")
    (folder / "garden_instructions.json").write_text(json.dumps({
        "version": 1, "workspace": None, "extension": "CORE_ONTOLOGY_MODIFICATION",
        "instructions": [
            {"op": "add_component", "name": "Hedge", "parent": "Location",
             "annotations": {"label": "Hedge", "comment": "A row of shrubs along a plot"}}]}),
        encoding="utf-8")
    module = build_module("garden", core, tmp_path / "garden.ttl", PLATFORM, folder=folder)
    assert URIRef(DICI + "Hedge") in _terms(module)
    assert URIRef(DICI + "HedgeAttribute") in _terms(module)
    assert not (_terms(module) & _terms(core))


def test_an_extension_may_not_redefine_a_module_term(tmp_path):
    """A workspace extension adds terms; it may not redeclare one of the core's or a
    module's. With the energy terms out of the core file, the validator has to read
    the modules too, or a redefined module term would pass."""
    from validate_extension import main
    term = sorted(_terms(MODULES["energy"]), key=str)[0]
    ext = tmp_path / "ext.ttl"
    ext.write_text(
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n"
        f"<{term}> a owl:Class ; rdfs:label \"Redefined\" ; rdfs:comment \"Redefined\" ;\n"
        "    rdfs:subClassOf <https://digicities.info/ontology#Component> .\n", encoding="utf-8")
    assert main([str(ext)]) != 0
