# Governance: who decides what goes where

Status: DRAFT for discussion. Nothing here is in force until the maintainers adopt it.

This note says who decides where a new term goes, and how the core, the modules and workspace extensions stay compatible. It adds the decisions that [`CORE_EVOLUTION.md`](CORE_EVOLUTION.md) leaves open. The technical rules themselves (what a module may and may not do) are in that document and are held by the tests.

## Roles

| Role | Who | Decides |
|---|---|---|
| Workspace owner | Whoever runs a workspace | The terms in that workspace's own extension. No approval needed. |
| Module steward | One named person per module, listed in the module's `README.md` | What enters that module, and its wording. |
| Core maintainers | Listed in `MAINTAINERS.md` (to be added) | What enters the core, when a release is cut, and any dispute. |

A steward is someone who works in the domain. Core maintainers should not all come from one domain once a second module exists.

## Where a new term goes

Ask these in order. The first "yes" decides.

1. **Does only one project need it?** It stays in that workspace's extension. This is the default and needs nobody's approval.
2. **Is it used in two or more workpackages, in one domain?** It goes into that domain's module. The module steward decides.
3. **Would a system in another domain need it too?** It goes into the core. The core maintainers decide.

The test for question 3 is practical: name a second domain and a concrete thing in it that the term describes without bending its definition. `Storage` passes (a battery, a water tank, a cold room). `StateOfCharge` does not.

When in doubt, choose the lower place. A term can move from a workspace to a module, or from a module to the core, without changing its address. It cannot move down again without breaking the data of whoever relied on it.

## How to propose

1. Open an issue with the term, its definition, its parent, and the workspaces already using it.
2. The steward or a maintainer answers within two weeks: accept, ask for changes, or decline with the reason.
3. An accepted term is added by pull request to the build inputs, with its labels, definition and examples. The checks must pass.
4. It ships in the next release.

Promotion still needs what `CORE_EVOLUTION.md` asks for: use in at least two workpackages, a settled definition, no competing definition, and the full set of annotations.

## Overlap between modules

A module may use only its own terms and the core's. So two modules can never share a term directly. When two modules need the same concept:

- **It is the same thing in both.** It is general, and it moves to the core. The steward of the module that holds it and the core maintainers agree the wording; both modules then use the core term. The address does not change.
- **It only looks the same.** Each module keeps its own term under its own name, and each says in a scope note how it differs from the other. A `skos:closeMatch` between them records the relation.

A module must not copy another module's term under a new name to avoid the first case.

Before a new module is accepted, its steward checks its terms against the core and every existing module and lists any overlap in the pull request. A check that reports label and synonym clashes across modules should be added to the tests when the second module arrives.

## Two workspaces, one name

If two workspaces give the same address to different things, either owner opens an issue. The maintainers do not pick a winner for a term that is in no module and not in the core: the owners agree, and one of them renames. If the term is being proposed for promotion, it is not promoted until this is settled.

## Compatibility

- **Versions.** The core and all modules are released together under one version number. A release note says which part each change is in.
- **What may change in a minor release.** Terms may be added. A term may be deprecated, with a pointer to its replacement. Nothing is removed and no address changes.
- **What needs a major release.** Removing a term, changing an address, or changing a definition so that existing data would mean something else.
- **Moving a term up** (workspace to module, module to core) is a minor change, because the address stays the same.
- **Deprecation.** A deprecated term stays for at least two minor releases before it may be removed in a major one.

## Disputes

The steward and the proposer try to agree first. If they cannot, the core maintainers decide by majority and record the reason in the issue. A decision can be reopened with new evidence of use, not with the same argument.

## Open questions for the maintainers

- Who are the core maintainers, and how is one added or replaced?
- Is two weeks a realistic answer time?
- Should a module steward be able to release the module alone, or only with a core release as now?
- When is the claims register described in `CORE_EVOLUTION.md` worth adding?
