"""Build core/dici_onto_core.ttl and each domain module from their sources.

The core is not edited by hand. It is built by replaying
``core/scaffold_instructions.json`` through the Digicities platform's Ontology
Manager (the same executor that builds every workspace extension) onto
``core/bare_core.ttl``:

- ``bare_core.ttl`` holds what is authored by hand: the top classes and
  branches, ``Component`` itself, ``Attribute`` and the value kinds,
  ``ComponentAttribute``, ``hasAttribute`` / ``hasComponentAttribute`` /
  ``hasIdentifier``, the ``linksComponent`` tree, the value and datatype
  properties, units and individuals.
- ``scaffold_instructions.json`` adds every component class, in hierarchy
  order, with its annotations. The Ontology Manager gives each its category
  (``<X>Attribute``) and general predicate (``has<X>Attribute``, range = the
  category), links the core's attributes, and keeps deprecated aliases for
  renamed terms.

So the core follows the Entity-Attribute-Relation pattern by construction,
exactly as an extension does.

A domain module (``modules/<name>/``, energy since 0.10.0) is built the same
way, on top of the built core: ``bare_<name>.ttl`` (its ontology header and
its hand-authored terms) and ``<name>_instructions.json`` are replayed onto the
core, and what the replay adds is the module, ``dici_onto_<name>.ttl``. A
module adds terms only: the build fails if it changes a triple of the core.

Usage::

    DIGICITIES_PLATFORM_DIR=/path/to/digicities-platform python tools/build_core.py
    python tools/build_core.py --platform /path/to/digicities-platform --out other.ttl
    python tools/build_core.py --bundle all.ttl   # also write the core and every module as one file

A build to the default place also refreshes the two files for people who want
to look at the whole ontology in one go, ``dici_onto_all.ttl`` and
``dici_onto_all.owl`` (the same statements as RDF/XML), and the core as RDF/XML,
``core/dici_onto_core.owl``.

A refused instruction fails the build with the executor's reasons.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import rdflib
from rdflib.compare import graph_diff

REPO_ROOT = Path(__file__).resolve().parent.parent
BARE_CORE = REPO_ROOT / "core" / "bare_core.ttl"
INSTRUCTIONS = REPO_ROOT / "core" / "scaffold_instructions.json"
CORE_TTL = REPO_ROOT / "core" / "dici_onto_core.ttl"
CORE_OWL = REPO_ROOT / "core" / "dici_onto_core.owl"
MODULES_DIR = REPO_ROOT / "modules"
ALL_TTL = REPO_ROOT / "dici_onto_all.ttl"
ALL_OWL = REPO_ROOT / "dici_onto_all.owl"
ALL_IRI = rdflib.URIRef("https://digicities.info/ontology/all")


class BuildError(RuntimeError):
    """An instruction was refused, or the platform could not be found."""


def _platform_dir(given: str | None) -> Path:
    found = given or os.environ.get("DIGICITIES_PLATFORM_DIR")
    if not found:
        raise BuildError("the platform checkout is needed to build the core: pass --platform "
                         "or set DIGICITIES_PLATFORM_DIR")
    path = Path(found).resolve()
    if not (path / "backend" / "ontology_manager" / "instructions.py").is_file():
        raise BuildError(f"{path} is not a digicities-platform checkout")
    return path


def _replay(start: Path, instructions: Path, platform_dir: Path) -> rdflib.Graph:
    """Replay ``instructions`` through the Ontology Manager onto a copy of ``start``."""
    if str(platform_dir) not in sys.path:
        sys.path.insert(0, str(platform_dir))
    with tempfile.TemporaryDirectory() as tmp:
        core_dir = Path(tmp) / "core"
        core_dir.mkdir()
        shutil.copy(start, core_dir / "dici_onto_core.ttl")
        previous = os.environ.get("ONTOLOGY_DIR")
        os.environ["ONTOLOGY_DIR"] = str(core_dir)
        try:
            from backend.ontology_manager.instructions import apply_extension_instructions
            from backend.workspace.storage import WorkspaceStorage

            workspace = Path(tmp) / "workspace"
            workspace.mkdir()
            report = apply_extension_instructions(
                json.loads(instructions.read_text(encoding="utf-8")),
                storage=WorkspaceStorage.local(str(workspace)), upload=False)
        finally:
            if previous is None:
                os.environ.pop("ONTOLOGY_DIR", None)
            else:
                os.environ["ONTOLOGY_DIR"] = previous
        refused = [r for r in report["results"] if r["status"] != "applied"]
        if refused:
            raise BuildError("instructions not applied:\n" + "\n".join(
                f"  {r['op']} {r['target']}: {r['status']} {r['message']}" for r in refused))
        built = rdflib.Graph()
        built.parse(core_dir / "dici_onto_core.ttl", format="turtle")
    return built


def _bind(g: rdflib.Graph, source: Path) -> None:
    for prefix, ns in rdflib.Graph().parse(source, format="turtle").namespaces():
        g.bind(prefix, ns, override=True)


def build(out: Path = CORE_TTL, platform: str | None = None) -> rdflib.Graph:
    """Replay the instructions onto the bare core; write and return the result."""
    built = _replay(BARE_CORE, INSTRUCTIONS, _platform_dir(platform))
    _bind(built, BARE_CORE)
    built.serialize(out, format="turtle")
    return built


def module_names() -> list[str]:
    """The domain modules in this repo, by folder name."""
    if not MODULES_DIR.is_dir():
        return []
    return sorted(p.name for p in MODULES_DIR.iterdir()
                  if (p / f"{p.name}_instructions.json").is_file())


def module_ttl(name: str) -> Path:
    return MODULES_DIR / name / f"dici_onto_{name}.ttl"


def ontology_files() -> list[Path]:
    """The built core and every built module: what to load for the whole ontology."""
    return [CORE_TTL] + [module_ttl(n) for n in module_names()]


def load_all() -> rdflib.Graph:
    """The core and every module in one graph."""
    g = rdflib.Graph()
    for f in ontology_files():
        g.parse(f, format="turtle")
    return g


def bundle(parts: list[rdflib.Graph]) -> rdflib.Graph:
    """The core and its modules as ONE ontology, for a tool that loads one file.

    Every statement of every part, except the parts' own ontology headers: one
    file with several headers, or one that imports an address, is not something
    a viewer opens cleanly. The one header it gets names what it holds."""
    from rdflib import DCTERMS, OWL, RDF, RDFS, Literal
    core = parts[0]
    head = next(core.subjects(RDF.type, OWL.Ontology))
    version = str(core.value(head, OWL.versionInfo))
    whole = rdflib.Graph()
    for part in parts:
        own = set(part.subjects(RDF.type, OWL.Ontology))
        for triple in part:
            if triple[0] not in own:
                whole.add(triple)
    whole.add((ALL_IRI, RDF.type, OWL.Ontology))
    whole.add((ALL_IRI, RDFS.label, Literal("Digicities ontology: the core and every module", lang="en")))
    whole.add((ALL_IRI, RDFS.comment, Literal(
        "The Digicities core and every domain module in one file, for looking at the whole "
        "ontology in a viewer or editor. It holds exactly their statements, apart from their "
        "ontology headers. Built from the core and the modules; never edited by hand.", lang="en")))
    whole.add((ALL_IRI, DCTERMS.source, head))
    for licence in core.objects(head, DCTERMS.license):
        whole.add((ALL_IRI, DCTERMS.license, licence))
    whole.add((ALL_IRI, OWL.versionInfo, Literal(version)))
    whole.add((ALL_IRI, OWL.versionIRI, rdflib.URIRef(f"{ALL_IRI}/{version}")))
    _bind(whole, BARE_CORE)
    return whole


def load_bundle() -> rdflib.Graph:
    """What the committed core and modules make as one ontology."""
    return bundle([rdflib.Graph().parse(f, format="turtle") for f in ontology_files()])


def build_module(name: str, core: rdflib.Graph, out: Path | None = None,
                 platform: str | None = None, folder: Path | None = None) -> rdflib.Graph:
    """Replay a module's instructions onto the built core plus the module's bare file;
    write and return what that adds to the core."""
    folder = folder or MODULES_DIR / name
    bare = folder / f"bare_{name}.ttl"
    with tempfile.TemporaryDirectory() as tmp:
        start = Path(tmp) / "start.ttl"
        (core + rdflib.Graph().parse(bare, format="turtle")).serialize(start, format="turtle")
        built = _replay(start, folder / f"{name}_instructions.json", _platform_dir(platform))
    # Blank nodes get new names on every parse, so compare by structure.
    _, added, lost = graph_diff(built, core)
    if len(lost):
        raise BuildError(f"module {name} changes the core; a module adds terms only. "
                         f"{len(lost)} core triples are gone, e.g. "
                         + "; ".join(map(str, list(lost)[:3])))
    module = rdflib.Graph() + added
    _bind(module, bare)
    module.serialize(out or module_ttl(name), format="turtle")
    return module


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--platform", help="digicities-platform checkout (or DIGICITIES_PLATFORM_DIR)")
    ap.add_argument("--out", type=Path, default=CORE_TTL, help="where to write the core")
    ap.add_argument("--bundle", type=Path, help="also write the core and every module as one file")
    args = ap.parse_args()
    # The platform's progress lines carry symbols a Windows console code page lacks.
    sys.stdout.reconfigure(errors="backslashreplace")
    try:
        g = build(args.out, args.platform)
        print(f"built {args.out} ({len(g)} triples)")
        parts = [g]
        for name in module_names():
            m = build_module(name, g, platform=args.platform)
            print(f"built {module_ttl(name)} ({len(m)} triples)")
            parts.append(m)
    except BuildError as e:
        print(e, file=sys.stderr)
        return 1
    whole = bundle(parts)
    targets = [(args.bundle, "turtle")] if args.bundle else []
    if args.out == CORE_TTL:
        targets += [(ALL_TTL, "turtle"), (ALL_OWL, "xml")]
        g.serialize(CORE_OWL, format="xml")
        print(f"wrote {CORE_OWL} ({len(g)} triples: the core as RDF/XML)")
    for path, fmt in targets:
        whole.serialize(path, format=fmt)
        print(f"wrote {path} ({len(whole)} triples: the core and {len(module_names())} module(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
