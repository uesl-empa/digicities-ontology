"""Annotation coverage: the core vocabulary and its modules must stay agent-mappable.

Agents onboarding new usecases map domain concepts (e.g. a WindPark) onto
core classes via descriptions, synonyms and examples — not names. These
tests keep that surface from regressing:

- every dici_onto term carries `rdfs:label` and `rdfs:comment`;
- every mapping-decision class (the Component subtree roots and the
  attribute kinds) carries `skos:definition` or `dici_onto:definition`,
  and at least one `skos:example`;
- the generated `docs/term-index.json` is not stale.
"""

import json
import subprocess
import sys
from pathlib import Path

import rdflib
from rdflib.namespace import OWL, RDF, RDFS, SKOS

REPO_ROOT = Path(__file__).parent.parent
CORE_TTL = REPO_ROOT / "core" / "dici_onto_core.ttl"
DOCS_DIR = REPO_ROOT / "docs"

DICI = rdflib.Namespace("https://digicities.info/ontology#")

# Classes where agents make parent-class mapping decisions: the direct
# children of Component plus the attribute kinds and cross-cutting roots.
# Every one of these must carry a definition and an example.
MAPPING_DECISION_CLASSES = [
    "Component",
    "Location",
    "Network",
    "Junction",
    "Actor",
    "Device",
    "Converter",
    "Storage",
    "EnergyConsumer",
    "EnergyGenerator",
    "EnergyCarrier",
    "Flow",
    "Process",
    "Resource",
    "Material",
    "Attribute",
    "PhysicalAttribute",
    "CategoricalAttribute",
    "DynamicAttribute",
    "CurveAttribute",
    "GeospatialAttribute",
    "TimeSeries",
    "Scenario",
    "Service",
    "ServiceRequirement",
    "ConfigurationAttribute",
    "ServiceConfiguration",
]


def _load_core() -> rdflib.Graph:
    """The core and its domain modules: the rules hold for every term of both."""
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from build_core import load_all
    return load_all()


def _dici_terms(g: rdflib.Graph) -> list[rdflib.URIRef]:
    terms = set()
    for rdf_type in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty):
        for s in g.subjects(RDF.type, rdf_type):
            if isinstance(s, rdflib.URIRef) and str(s).startswith(str(DICI)):
                terms.add(s)
    return sorted(terms)


def test_every_term_has_label_and_comment():
    g = _load_core()
    missing_label = []
    missing_comment = []
    for term in _dici_terms(g):
        if not list(g.objects(term, RDFS.label)):
            missing_label.append(str(term))
        if not list(g.objects(term, RDFS.comment)):
            missing_comment.append(str(term))
    assert not missing_label, f"terms missing rdfs:label: {missing_label}"
    assert not missing_comment, f"terms missing rdfs:comment: {missing_comment}"


def test_mapping_decision_classes_have_definition_and_example():
    g = _load_core()
    missing_def = []
    missing_example = []
    for name in MAPPING_DECISION_CLASSES:
        cls = DICI[name]
        assert (cls, RDF.type, OWL.Class) in g, f"expected core class missing: {name}"
        has_def = list(g.objects(cls, SKOS.definition)) or list(g.objects(cls, DICI.definition))
        if not has_def:
            missing_def.append(name)
        if not list(g.objects(cls, SKOS.example)):
            missing_example.append(name)
    assert not missing_def, f"mapping-decision classes missing a definition: {missing_def}"
    assert not missing_example, f"mapping-decision classes missing skos:example: {missing_example}"


def test_location_carries_site_synonym():
    """Regression anchor for the WindPark→Location mapping failure."""
    g = _load_core()
    alt_labels = {str(o) for o in g.objects(DICI.Location, SKOS.altLabel)}
    assert "Site" in alt_labels, f"Location lost its 'Site' synonym; altLabels: {alt_labels}"


def test_legacy_annotation_properties_bridge_to_skos():
    g = _load_core()
    assert (DICI.definition, RDFS.subPropertyOf, SKOS.definition) in g
    assert (DICI.Synonymous, RDFS.subPropertyOf, SKOS.altLabel) in g
    assert (DICI.abbreviation, RDFS.subPropertyOf, SKOS.altLabel) in g


def test_deprecated_spelling_bridges_to_canonical():
    """linksInputyEntityTo (the historical misspelling the platform writes) must
    stay owl:deprecated AND bridged as a subproperty, so canonical-name queries
    reach typo-written data through RDFS inference."""
    g = _load_core()
    dep = DICI.linksInputyEntityTo
    assert (dep, OWL.deprecated, rdflib.Literal(True)) in g
    assert (dep, RDFS.subPropertyOf, DICI.linksInputEntityTo) in g


def test_no_object_and_datatype_double_typing():
    """OWL DL forbids one IRI being both an object and a datatype property —
    the hasDataPoints regression (duplicate term-index entries)."""
    g = _load_core()
    obj = set(g.subjects(RDF.type, OWL.ObjectProperty))
    dat = set(g.subjects(RDF.type, OWL.DatatypeProperty))
    both = sorted(str(t) for t in obj & dat)
    assert not both, f"terms typed as both object and datatype property: {both}"


def test_term_index_is_fresh(tmp_path):
    """docs/term-index.{json,md} must match a regeneration from the TTL."""
    subprocess.run(
        [sys.executable, str(REPO_ROOT / "tools" / "generate_term_index.py"), "--out", str(tmp_path)],
        check=True,
        capture_output=True,
    )
    for fname in ("term-index.json", "term-index.md"):
        committed = (DOCS_DIR / fname).read_text(encoding="utf-8")
        regenerated = (tmp_path / fname).read_text(encoding="utf-8")
        assert committed == regenerated, (
            f"docs/{fname} is stale — run `python tools/generate_term_index.py` and commit the result"
        )


def test_term_index_json_shape():
    payload = json.loads((DOCS_DIR / "term-index.json").read_text(encoding="utf-8"))
    terms = {t["name"]: t for t in payload["terms"]}
    assert len(terms) > 200
    loc = terms["Location"]
    assert "Site" in loc["altLabels"]
    assert loc["parentChainToRoot"] == ["Component"]
    assert terms["Turbine"]["parentChainToRoot"] == ["EnergyConverter", "Converter", "Component"]


def test_configuration_and_catalogue_terms_stay_outside_topology():
    """Configuration describes how a model runs and catalogue links record where
    values came from — neither is system topology. A ServiceConfiguration is not a
    Component (scenario sync would treat it as part of the system), and neither
    appliesTo nor derivedFromCatalogue may be walked as a component link."""
    g = _load_core()
    sub = lambda a, b: (a, RDFS.subClassOf, b) in g or any(  # noqa: E731
        sub(p, b) for p in g.objects(a, RDFS.subClassOf))
    assert sub(DICI.ConfigurationAttribute, DICI.Attribute)
    assert not sub(DICI.ServiceConfiguration, DICI.Component)
    for prop in (DICI.appliesTo, DICI.derivedFromCatalogue, DICI.hasConfigurationParameter):
        assert (prop, RDFS.subPropertyOf, DICI.linksComponent) not in g, prop
    assert (DICI.derivedFromCatalogue, RDFS.subPropertyOf,
            rdflib.URIRef("http://www.w3.org/ns/prov#wasDerivedFrom")) in g
    assert (DICI.configures, OWL.inverseOf, DICI.hasConfiguration) in g
