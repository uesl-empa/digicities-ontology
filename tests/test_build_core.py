"""The core is built, not edited: these tests hold the build to its promises.

- the committed ``core/dici_onto_core.ttl`` is exactly what ``tools/build_core.py``
  produces from ``core/bare_core.ttl`` + ``core/scaffold_instructions.json``, and
  each committed module what it produces from the module's sources on that core;
- the core follows the Entity-Attribute-Relation pattern (the platform's
  ``check_pattern`` finds nothing);
- no term of the previous release disappears silently: it is still in the core
  or a module, a
  deprecated alias of its replacement, or listed as removed in the CHANGELOG;
- labels and comments of the terms that stayed are unchanged, except the changes
  listed in ``INTENDED_ANNOTATION_CHANGES`` with their reason;
- README, ``owl:versionInfo`` and the CHANGELOG name the same version.

The build and pattern tests need a digicities-platform checkout (the Ontology
Manager lives there): set ``DIGICITIES_PLATFORM_DIR``. Without it they skip and
say so; CI sets it.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import rdflib
from rdflib import OWL, RDF, RDFS, URIRef
from rdflib.compare import isomorphic, graph_diff

REPO_ROOT = Path(__file__).parent.parent
CORE_TTL = REPO_ROOT / "core" / "dici_onto_core.ttl"
DICI = rdflib.Namespace("https://digicities.info/ontology#")
ONTOLOGY_IRI = URIRef("https://digicities.info/ontology")
# The previous release (v0.6.0, the first core built through the Ontology Manager).
PREVIOUS_RELEASE = "adc856d"
# Terms of the previous release removed on purpose (no replacement exists).
REMOVED: set = set()

PLATFORM = os.environ.get("DIGICITIES_PLATFORM_DIR")
sys.path.insert(0, str(REPO_ROOT / "tools"))
from build_core import load_all, module_names, module_ttl  # noqa: E402
needs_platform = pytest.mark.skipif(
    not PLATFORM, reason="set DIGICITIES_PLATFORM_DIR to a digicities-platform checkout")


def _core() -> rdflib.Graph:
    return rdflib.Graph().parse(CORE_TTL, format="turtle")


def _previous() -> rdflib.Graph:
    try:
        text = subprocess.run(
            ["git", "show", f"{PREVIOUS_RELEASE}:core/dici_onto_core.ttl"], cwd=REPO_ROOT,
            capture_output=True, text=True, encoding="utf-8", check=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        pytest.skip(f"previous release {PREVIOUS_RELEASE} not in this clone ({e}); "
                    "fetch the full history")
    return rdflib.Graph().parse(data=text, format="turtle")


def _terms(g: rdflib.Graph):
    return {s for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty,
                        OWL.AnnotationProperty)
            for s in g.subjects(RDF.type, t)
            if isinstance(s, URIRef) and s.startswith(str(DICI))}


@needs_platform
def test_build_reproduces_the_committed_core(tmp_path):
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    from build_core import build
    built = build(tmp_path / "core.ttl", PLATFORM)
    committed = _core()
    if not isomorphic(built, committed):
        _, only_built, only_committed = graph_diff(built, committed)
        pytest.fail("the committed core is not what the build produces; run "
                    "tools/build_core.py.\nonly in the build: "
                    + "\n".join(map(str, list(only_built)[:10]))
                    + "\nonly committed: " + "\n".join(map(str, list(only_committed)[:10])))


@needs_platform
def test_build_reproduces_each_committed_module(tmp_path):
    from build_core import build, build_module
    core = build(tmp_path / "core.ttl", PLATFORM)
    for name in module_names():
        built = build_module(name, core, tmp_path / f"{name}.ttl", PLATFORM)
        committed = rdflib.Graph().parse(module_ttl(name), format="turtle")
        assert isomorphic(built, committed), \
            f"modules/{name} is not what the build produces; run tools/build_core.py"


@needs_platform
def test_core_follows_the_pattern():
    if PLATFORM not in sys.path:
        sys.path.insert(0, PLATFORM)
    from backend.ontology_scaffold import check_pattern
    assert check_pattern(_core()) == []
    for name in module_names():
        assert check_pattern(_core() + rdflib.Graph().parse(module_ttl(name))) == [], name


@needs_platform
def test_every_attribute_group_is_marked_and_nothing_else_is():
    """A class that only groups a component's attributes looks, in an ontology
    browser, like a concept with no content. The mark lets a browser or a term
    list set it apart; a concept wrongly marked would be hidden."""
    if PLATFORM not in sys.path:
        sys.path.insert(0, PLATFORM)
    from backend.ontology_scaffold import component_classes, own_category
    g = load_all()
    groups = {own_category(g, c) for c in component_classes(g) | {DICI.Component}} - {None}
    marked = _attribute_groups(g)
    assert groups - marked == set(), f"groups without the mark: {sorted(groups - marked)}"
    assert marked - groups == set(), f"marked but not a group: {sorted(marked - groups)}"


def test_an_attribute_group_is_described_for_a_reader():
    g = load_all()
    assert _attribute_groups(g), "no class carries isAttributeGroup"
    for group in sorted(_attribute_groups(g)):
        comments = [str(c) for c in g.objects(group, RDFS.comment)]
        assert len(comments) == 1, f"{group}: {comments}"
        text = comments[0]
        assert text.startswith("Groups the attributes of "), f"{group}: {text}"
        for wrong in (" a A", " a E", " a I", " a O", " a U"):
            assert wrong not in text, f"{group}: {text}"


def test_no_term_of_the_previous_release_disappears_silently():
    old, new = _previous(), load_all()
    gone = []
    for term in sorted(_terms(old) - _terms(new)):
        if term in REMOVED:
            continue
        gone.append(term)
    assert not gone, f"terms gone without a deprecated alias: {gone}"
    already = set(old.subjects(OWL.deprecated, None))
    for alias in set(new.subjects(OWL.deprecated, None)) - already:
        targets = set(new.objects(alias, OWL.equivalentClass)) \
            | set(new.objects(alias, OWL.equivalentProperty))
        assert len(targets) == 1, f"{alias} must point at exactly one replacement"
        assert next(iter(targets)) in _terms(new), f"{alias} points at a missing term"


# Annotations this release changes on purpose, with the reason.
INTENDED_ANNOTATION_CHANGES = {
    DICI.hasSource: "0.7.0: flow topology only; provenance is hasReference",
    DICI.basedOn: "0.7.0: states that a scenario inherits the overrides of its parent",
    DICI.AggregateAttribute: "0.7.0: the aggregate class is declared with aggregatesAttribute "
                             "and usesStatistic",
    DICI.carriesResource: "0.9.0: a component link, under linksComponent",
    DICI.linkType: "0.11.0: says what the data holds (how the link was made); whether a link "
                   "exists outside the scenario is mirrorsLink",
}


def _attribute_groups(g: rdflib.Graph) -> set:
    return set(g.subjects(DICI.isAttributeGroup, None))


def _reworded_in_0_11_1(g: rdflib.Graph) -> set:
    """0.11.1 rewrote the description of every attribute group for a reader in
    an ontology browser, and corrected "a"/"an" in the description of the
    property that points at each group."""
    groups = _attribute_groups(g)
    return groups | {p for group in groups for p in g.subjects(RDFS.range, group)}


def test_labels_and_comments_of_kept_terms_are_unchanged():
    old, new = _previous(), load_all()
    deprecated = set(new.subjects(OWL.deprecated, None))
    changed = []
    for term in sorted((_terms(old) & _terms(new)) - deprecated - set(INTENDED_ANNOTATION_CHANGES)):
        if term in _reworded_in_0_11_1(new):
            assert set(old.objects(term, RDFS.label)) == set(new.objects(term, RDFS.label)), term
            continue
        for prop in (RDFS.label, RDFS.comment):
            if set(old.objects(term, prop)) != set(new.objects(term, prop)):
                changed.append(f"{term} {prop}")
    assert not changed, "annotations changed:\n" + "\n".join(changed)


def test_version_is_the_same_everywhere():
    g = _core()
    versions = {str(v) for v in g.objects(ONTOLOGY_IRI, OWL.versionInfo)}
    assert len(versions) == 1, f"owl:versionInfo: {versions}"
    version = versions.pop()
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    first = re.search(r"^## \[(\d+\.\d+\.\d+)\]", changelog, re.M)
    assert first and first.group(1) == version, \
        f"CHANGELOG's latest release {first and first.group(1)} != owl:versionInfo {version}"
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    named = set(re.findall(r"\bv(\d+\.\d+\.\d+)\b", readme))
    assert named == {version}, f"README names {named}, the core is {version}"
    iris = {str(i) for i in g.objects(ONTOLOGY_IRI, OWL.versionIRI)}
    assert iris == {f"{ONTOLOGY_IRI}/{version}"}, f"owl:versionIRI {iris}, the core is {version}"
    bibtex = set(re.findall(r"version\s*=\s*\{(\d+\.\d+\.\d+)\}", readme))
    assert bibtex == {version}, f"README BibTeX version {bibtex}, the core is {version}"
    cff = (REPO_ROOT / "CITATION.cff").read_text(encoding="utf-8")
    cff_version = re.search(r"^version:\s*(\S+)", cff, re.M)
    assert cff_version and cff_version.group(1) == version, \
        f"CITATION.cff version {cff_version and cff_version.group(1)}, the core is {version}"
    for name in module_names():
        m = rdflib.Graph().parse(module_ttl(name), format="turtle")
        iri = URIRef(f"{ONTOLOGY_IRI}/{name}")
        assert {str(v) for v in m.objects(iri, OWL.versionInfo)} == {version}, \
            f"module {name} is not at the core's version {version}"
        assert {str(i) for i in m.objects(iri, OWL.versionIRI)} == {f"{iri}/{version}"}
