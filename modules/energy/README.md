# Energy module

The energy branch of the Digicities ontology, beside the domain-neutral core.

- `dici_onto_energy.ttl` is the module: BUILT by `tools/build_core.py`, never edited by hand. It declares `<https://digicities.info/ontology/energy>`, which imports the core.
- `bare_energy.ttl` is its hand-authored part: the ontology header, `ElectricityDemandProfile` and `carriesEnergyCarrier`.
- `energy_instructions.json` holds the Ontology Manager operations that add its component classes, with their categories, predicates, attributes and deprecated aliases.

What is in it: energy carriers (`EnergyCarrier` and its subclasses), `EnergyConsumer`, `EnergyGenerator`, `EnergyConverter` and `Turbine`, `EnergyStorage` and `StateOfCharge`, `EnergyCarrierFlow` and the electricity, gas, heat and liquid fuel flows, the electricity, gas and heat meters, `PowerSensor`, `SolarResource` and `Wind`: 55 classes and 34 object properties.

Its terms are in the `dici_onto:` namespace with the same IRIs they had in core 0.9.0, so data written before the split reads the same with the core and this module loaded. It adds terms only: it changes nothing the core says, and the core uses none of its terms. Of the core's terms it states one thing the core leaves open: the default units of four general attributes, `FlowRate`, `FlowCapacity` and `ProcessCapacity` in kW and `StorageCapacity` in kWh, so an energy workspace reads them as before 0.10.0.

Load it beside the core:

```python
import rdflib
g = rdflib.Graph()
g.parse("core/dici_onto_core.ttl", format="turtle")
g.parse("modules/energy/dici_onto_energy.ttl", format="turtle")
```
