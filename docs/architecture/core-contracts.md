# Core Domain Contracts

## Purpose

Core contracts establish a common vocabulary and data exchange format
for all Nosedive modules.

## Data flow

Source -> Evidence -> Assertion -> Entity / Relationship -> Observation

This represents a conceptual flow. It does not imply that every
observation must originate from an assertion.

## Entity

Represents a person, company, organization or other identifiable subject.

An entity identifier is not proof that two records refer to the same
real-world subject. Identity resolution must preserve uncertainty and
support review.

## Source

Identifies where information was obtained and when it was retrieved.

Only sources that may lawfully and technically be accessed are eligible.

## Evidence

Stores traceability information connecting an evidence artifact to its
source.

Evidence must retain enough provenance for verification without
unnecessarily reproducing personal or copyrighted content.

The stance of evidence is defined on each association, not on the Evidence
record itself.

## Evidence associations

Assertions, relationships and observations use `evidence_links` to associate
evidence with a record. Each link contains an `evidence_id` and a `stance`.

Supported stance values:
- `supports`
- `contradicts`
- `contextual`
- `unclear`

A single evidence artifact may have different stances when associated with
different records. Assertions and relationships require at least one
evidence link. Observation evidence links are optional.

## Assertion

Represents a claim about an entity.

The assertion kind distinguishes:
- observed
- source_reported
- inferred

Inferences must never be presented as directly observed facts.

## Relationship

Represents an evidenced connection between two entities.

A relationship must not be inferred solely from name similarity.

## Observation

Represents a measurement or observation at a specific time.

Measurements must retain their unit, methodology and evidence where
available.

## Independence of analytical domains

Search relevance, popularity, visibility, trust and community reputation
are separate concepts. Their signals must not be silently conflated.
