# Digicities ontology

Digicities is a requirements-driven semantic layer that connects models to the data they need: each model states its inputs as requirements against a shared ontology, and the platform finds, checks and delivers that data from a knowledge graph.

This repository holds that shared ontology (OWL/RDF, CC BY 4.0). It is the vocabulary both sides use. People who hold data describe their system with it, as components with attributes: a building, a turbine, a district, a sensor, a process. People who build models state what their model needs in the same terms, for example `WindTurbine.HubHeight`. Because both sides use the same terms, the [Digicities platform](https://github.com/uesl-empa/digicities-platform) can match a model's requirements to the data without a hand-written translation for each pair.

Concretely, the ontology has two parts. The **core** names no domain: a small set of upper-level classes (`Component`, `Process`, `Flow`, `Resource`, `Network`, `Location`, `Device`, `Material`, `Observation`, ...), the attribute types used to attach values to instances (physical, cost, categorical, event, curve, data path, identifier, ...; see [`docs/attribute-types.md`](docs/attribute-types.md)), and the patterns for time series, configuration, catalogues, collections and provenance. Each domain is a **module** beside it; the first is **energy** (energy carriers, consumers, generators, converters, storage and flows, meters and sensors for electricity, gas and heat, solar and wind resources). Energy systems are where it started, not its limit. The TTL files work on their own with any RDF tool.

## Structure

```
core/
├── dici_onto_core.ttl          # the domain-neutral core: BUILT, never edited by hand
├── bare_core.ttl               # the hand-authored part (top classes, value kinds, link and value properties)
├── scaffold_instructions.json  # Ontology Manager ops that add every component class and its scaffold
└── qudt_units.txt              # QUDT unit list referenced by Physical/Cost attributes
modules/
└── energy/
    ├── dici_onto_energy.ttl    # the energy module: BUILT on the core, never edited by hand
    ├── bare_energy.ttl         # its ontology header and hand-authored terms
    └── energy_instructions.json  # Ontology Manager ops that add its component classes and their scaffold
docs/
├── overview.md          # scope, design principles, namespaces
├── attribute-types.md   # the attribute-type classes and what they model
├── class-hierarchy.md   # full class list grouped by upper concept
├── CORE_EVOLUTION.md    # how workspace extensions become core
├── GOVERNANCE.md        # draft: who decides what goes into the core or a module
├── AGENT_MAPPING_GUIDE.md  # mapping procedure + decision tree for onboarding agents
├── term-index.json      # generated agent-facing term lookup (labels, comments, SKOS)
└── term-index.md        # human-readable rendering of the term index
tools/
├── build_core.py            # builds the core and each module through the platform's Ontology Manager
├── validate_extension.py    # library for partners to validate their workspace's extensions
└── generate_term_index.py   # regenerates docs/term-index.{json,md} from the TTL
tests/
├── test_parses.py       # rdflib smoke parse + sanity-check triple count
├── test_annotations.py  # annotation coverage + stale-term-index guard
├── test_build_core.py   # rebuild == committed core and modules; the pattern holds; versions agree
├── test_modules.py      # the core stands alone; a module only adds terms
└── test_inverses.py     # no two properties share an inverse
```

## Managing Ontology Extensions

This repo holds **the core ontology and its domain modules**, versioned and released together. Extensions (new classes and properties your project needs) are authored in the Digicities workspace that uses them, in the workspace's own `ontology/extensions/*.ttl` files and also the workspace graph. Extensions use the same `dici_onto:` namespace as core. Two reasons:

- SPARQL queries find core and extension terms uniformly. No UNION over multiple namespaces.
- Concepts that later get promoted into core don't change IRI. Workspace data and queries keep working unchanged.

See [`docs/CORE_EVOLUTION.md`](docs/CORE_EVOLUTION.md) for the full model: the three-stage workspace → multi-workspace → core lifecycle, the service compatibility contract, and what's deferred until the corpus matures.

When you've drafted an extension TTL in your workspace, validate it locally:

```bash
python tools/validate_extension.py /path/to/<workspace>/ontology/extensions/<your_extension>.ttl
```

(The platform's workspace provisioner runs an equivalent parse check at workspace open. Running the script locally is faster.)

## Quick start (Python / rdflib)

```bash
pip install rdflib
```

```python
import rdflib
g = rdflib.Graph()
g.parse("core/dici_onto_core.ttl", format="turtle")              # the core, no domain
g.parse("modules/energy/dici_onto_energy.ttl", format="turtle")  # add the energy module if you need it
print(len(g), "triples")
```

## Download and inspect

To look at the ontology you need one file. Nothing has to be built or installed.

| You want | Take |
|---|---|
| The whole ontology, the core and every module | [`dici_onto_all.ttl`](https://github.com/uesl-empa/digicities-ontology/releases/latest/download/dici_onto_all.ttl) (Turtle) or [`dici_onto_all.owl`](https://github.com/uesl-empa/digicities-ontology/releases/latest/download/dici_onto_all.owl) (RDF/XML) |
| The core alone, which names no domain | [`dici_onto_core.ttl`](https://github.com/uesl-empa/digicities-ontology/releases/latest/download/dici_onto_core.ttl) (Turtle) or [`dici_onto_core.owl`](https://github.com/uesl-empa/digicities-ontology/releases/latest/download/dici_onto_core.owl) (RDF/XML) |
| The energy module alone | [`dici_onto_energy.ttl`](https://github.com/uesl-empa/digicities-ontology/releases/latest/download/dici_onto_energy.ttl), with the core beside it |

The same files are in this repository: `dici_onto_all.ttl` and `dici_onto_all.owl` at the top, the core in `core/`, each module in `modules/<name>/`.

- **Protégé**: File > Open, and pick `dici_onto_all.ttl`. For one module, put the core and the module's file in the same folder and open the module's file.
- **A viewer that reads RDF/XML only** (the [Ontology Playground](https://microsoft.github.io/Ontology-Playground/), for example): download `dici_onto_all.owl` and import it there; `dici_onto_core.owl` is the smaller picture, the core alone.
- **Code**: see the quick start below.

`dici_onto_all` holds exactly the statements of the core and the modules, apart from their ontology headers; it is built with them and a test fails if it drifts. Use it to look. Data and tools that load the ontology should load the core and the modules they use.

## Quick start

Drop `core/dici_onto_core.ttl` into your triplestore as a named graph, and each module your data uses beside it. A tool that loads one file can have the core and every module in one: `python tools/build_core.py --bundle dici_onto_all.ttl`. The platform loads it (with the workspace's extensions) into `<http://ontology_dici_onto>`; instance data goes to `<http://classes_and_attributes>`. The ontology declares itself as `<https://digicities.info/ontology>` and uses the `dici_onto:` prefix (`https://digicities.info/ontology#`).

## Namespace

Canonical prefix: `dici_onto: <https://digicities.info/ontology#>`

The ontology re-uses QUDT for units and quantity kinds (`http://qudt.org/schema/qudt/`, `http://qudt.org/vocab/unit/`), QUDT currencies (`http://qudt.org/vocab/currency/`) for monetary values, SKOS for mapping annotations, PROV-O for provenance (`hasReference`, `derivedFromCatalogue` and `basedOn` are sub-properties of `prov:wasDerivedFrom`), and Dublin Core terms for its own metadata. The full table is in [`docs/overview.md`](docs/overview.md#namespaces).

## Versioning

Semver. The current release is **v0.11.1**: the classes that only group a component's attributes are marked (`isAttributeGroup`) and described for a reader, so a browser can set them apart from real concepts. The release before (0.11.0) let a scenario's `ComponentLink` name the real link it restates (`mirrorsLink`); one without it is assumed for the scenario. The release before that split the core into a domain-neutral core and an energy module, with no term changed. The release before made what a flow carries (`carriesResource`, `carriesEnergyCarrier`) a component link, under `linksComponent`. The one before that added what a service returns (`ComponentAttributeOutput`). The release before that was the provenance release: `hasReference` is the core's property for where data came from, `hasSource` is only the flow property, the core no longer gives `qudt:unit` and `qudt:value` Digicities meaning, and a scenario inherits the overrides of the scenarios it is `basedOn`. Since the scaffold release (0.6.0) the core is built by replaying `core/scaffold_instructions.json` through the Digicities platform's Ontology Manager onto `core/bare_core.ttl`, so every component class has its category and general predicate by construction (range = the category), exactly like a workspace extension. A module is built the same way, on top of the built core. Renamed terms stay one release as `owl:deprecated` aliases. See [`CHANGELOG.md`](CHANGELOG.md).

To change the core, edit `bare_core.ttl` or `scaffold_instructions.json`, then rebuild:

```
DIGICITIES_PLATFORM_DIR=/path/to/digicities-platform python tools/build_core.py
```

`tests/test_build_core.py` fails when the committed core differs from what the build produces.

Downstream consumers (notably the Digicities platform) vendor a tagged copy of `core/dici_onto_core.ttl` rather than depending on this repo at build time. The platform records the vendored version in its own `services/graphdb/ontology/VERSION` file.

## Contributing

Issues and PRs welcome. For new classes or attribute types, please:

1. Add a clear `rdfs:label` and `rdfs:comment` in English.
2. Pick the right parent class. Most domain classes inherit from `Component`, `Process`, `Flow`, or `Resource`.
3. Run `pytest` to confirm the file still parses.

## Funding & acknowledgements

Digicities was funded through the SFOE P+D program under the ERA-Net Smart Energy Systems joint initiative *Digital Transformation for the Energy Transition*, grant agreement No 88397.

The authors thank all Digicities project collaborators and contributors who helped guide the development of the platform and the ontology.

The open-source release of this project (repository split, license audit, CI scaffolding, deployment documentation) was prepared with the assistance of [Claude Code](https://claude.com/claude-code).

## How to cite

If you use the Digicities ontology in published work, please cite it:

```bibtex
@dataset{digicities-ontology,
  title   = {Digicities Ontology},
  author  = {Allan, James},
  year    = {2026},
  version = {0.11.1},
  url     = {https://github.com/uesl-empa/digicities-ontology},
}
```

The same metadata is in [`CITATION.cff`](CITATION.cff) ("Cite this repository" on GitHub). A Zenodo DOI per release will be added once the Zenodo integration is enabled for this repository.

Or in prose: *"... modelled using the Digicities ontology (https://github.com/uesl-empa/digicities-ontology)."*

If you also use the platform, please cite it separately. See [`digicities-platform`](https://github.com/uesl-empa/digicities-platform#how-to-cite).

## License

[Creative Commons Attribution 4.0 International](LICENSE) (CC BY 4.0). You may use, redistribute, and adapt the ontology for any purpose, including commercial, as long as you give appropriate credit.
