# Class hierarchy

Full list of classes defined in the core (`core/dici_onto_core.ttl`) and its modules, grouped by upper concept. A class marked *(energy)* is in the energy module (`modules/energy/dici_onto_energy.ttl`); every other class is in the core, which names no domain. For per-term descriptions, synonyms and examples (the annotations agents map new concepts with), see the generated [term index](term-index.md) and the [mapping guide](AGENT_MAPPING_GUIDE.md). To regenerate this list, run:

```python
import rdflib
g = rdflib.Graph()
g.parse("core/dici_onto_core.ttl", format="turtle")
g.parse("modules/energy/dici_onto_energy.ttl", format="turtle")
for s, _, _ in g.triples((None, rdflib.RDF.type, rdflib.OWL.Class)):
    if str(s).startswith("https://digicities.info/ontology#"):
        print(str(s).split("#")[1])
```

## Top-level concepts

- `Component` — physical infrastructure entities
- `Process` — transformations and operations
- `Flow` — what moves through the system
- `Resource` — sources of energy or material, or anything else a system draws on
- `Network` — connectivity layer
- `Location` — spatial context
- `Attribute` — measurable properties (see [attribute-types.md](attribute-types.md))
- `Reference` — citation entries (`ReferenceType` value set, e.g. the `DOI` individual)
- `Scenario` — what-if container
- `Assumption` — `AssumptionSingle` and `AssumptionSeries` variants
- `TimeSeries` — `HistoricTimeSeries`, `LiveTimeSeries`, `FutureTimeSeries`
- `Actor`, `Service`, `ServiceRequirement`, `ServiceConfiguration` — system-actor concepts
- `TemporalPrecision` — value set (named individuals `Year`, `YearMonth`, `Date`, `DateTime`, `Unknown`) for event-attribute temporal granularity
- `Observation` — observed data with no modelled equipment behind it (see Observations below)

## Components

Physical things in the world.

- `Component`
  - `Converter`, `EnergyConverter` *(energy)*, `MaterialConverter`, `Turbine` *(energy)*
  - `Storage`, `EnergyStorage` *(energy)*, `MaterialStorage`
  - `Sensor`, `FlowSensor`, `PowerSensor` *(energy)*, `PressureSensor`, `TemperatureSensor`
  - `Meter`, `ElectricityMeter` *(energy)*, `GasMeter` *(energy)*, `HeatMeter` *(energy)*
  - `Controller`, `Actuator`, `Switch`, `Valve`, `Damper`, `CircuitBreaker`
  - `EnergyConsumer` *(energy)*, `EnergyGenerator` *(energy)*
  - `Device` — generic catch-all
  - `Junction` — connection nodes
  - `ComponentLink` — connectivity edges
  - `ComponentAttributeRequirement`, `ComponentComponentRequirement` — schema constraints

## Observations

Observed phenomena that stand on their own — use when only the observed data matters and no sensor or equipment is part of the model. If the observing device IS modelled, attach the data to it (`Sensor`, `Meter`) instead.

- `Observation`
  - `WeatherObservation` — observed weather conditions at a place
    - `CompositeWeatherObservation` — many weather variables in one artefact, typically a weather file (EPW/TMY) referenced via `hasDataPath`

## Processes

What happens inside or between components.

- `Process`
  - `ConversionProcess`
  - `StorageProcess`
  - `TransportProcess`

## Flows

Stuff that moves.

- `Flow`
  - `MaterialFlow`
  - `InformationFlow`
  - `EnergyCarrierFlow` *(energy)*
    - `ElectricityFlow`, `HeatFlow`, `GasFlow`, `LiquidFuelFlow` *(energy)*

## Energy carriers (energy module)

- `EnergyCarrier`
  - `ElectricityCarrier`
  - `HeatCarrier`, `ColdCarrier`, `ThermalEnergyCarrier`
  - `FuelCarrier`
    - `GaseousFuelCarrier`, `LiquidFuel`, `SolidFuel`

## Resources

Where energy/material comes from.

- `Resource`
  - `RenewableResource`
    - `SolarResource` *(energy)*, `Wind` *(energy)*
  - `NonRenewableResource`

## Networks

- `Network` — physical or logical connectivity layer

## Attribute classes

See [attribute-types.md](attribute-types.md) for full descriptions.

- `Attribute`
  - `PhysicalAttribute`, `SimpleCostAttribute`, `UnitBasedCostAttribute`
  - `CategoricalAttribute`, `EventAttribute`, `ComponentAttribute`
  - `CurveAttribute`, `CustomPhysicalRatioAttribute`, `AnnotationAttribute`
  - `SimpleValueAttribute`, `StaticAttribute`, `DynamicAttribute`
  - `GeospatialAttribute`
  - Domain-specific `…Attribute` subclasses for each component/flow/resource class (e.g. `EnergyConsumerAttribute`, `ConverterAttribute`, `MeterAttribute`, …). Each only groups the attributes of one component class, so a query can ask for "all attributes of an X". They are helper classes, not concepts: each carries `isAttributeGroup true`, and a browser or term list can hide or grey them.

### The scaffold of a component class (since v0.6.0, built for every component)

Every component class `X` has, under its parent's:

- a **category** `XAttribute` (`⊑` the parent's category): its attributes sit under it;
- a **general predicate** `has<X>Attribute` (`⊑` the parent's general predicate) with `rdfs:domain X` and `rdfs:range XAttribute`. The range is the category and nothing else, so a tool reads a component's category from it;
- one **link predicate** per linked attribute `A`: `has<X><A>Attribute` (`⊑ has<X>Attribute`, domain `X`, range `A`).

The core file is built by the Ontology Manager (`tools/build_core.py`), so the core's scaffold and an extension's are made by the same operations. Renamed scaffold terms (`LiquidFuelCarrierAttribute`, `hasSolarAttribute`, ...) are kept one release as `owl:deprecated` aliases.

## Time series

- `TimeSeries`
  - `HistoricTimeSeries`
  - `LiveTimeSeries`
  - `FutureTimeSeries`

## Capacities, ratings, states

- `FlowCapacity`, `FlowRate`
- `ProcessCapacity`
- `StorageCapacity`, `StateOfCharge` *(energy)*
- `SwitchState`, `ActuatorPosition`, `SetPoint`
- `Efficiency`, `SamplingRate`, `MeasurementAccuracy`, `MeasurementValue`, `MeterReading`

## Scenarios & assumptions

- `Scenario`
- `Assumption`
  - `AssumptionSingle`, `AssumptionSeries`

## Materials

- `Material`, `MaterialAttribute`

## System actors

- `Actor`, `ActorAttribute`
- `Service`, `ServiceRequirement`
- `ServiceConfiguration` — a configuration profile of one service (not a component); its parameters are `ConfigurationAttribute`s

---

If a class you need is missing, the standard pattern is:

1. Create an extension TTL with the new class as a subclass of the most specific existing parent.
2. Load it as a separate named graph in your triplestore.
3. If the class is genuinely reusable across projects, open a PR against this repo.
