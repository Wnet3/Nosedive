# Nosedive Shared Contracts

This directory contains language-neutral data contracts shared across
Nosedive services and applications.

## Versioning

Contracts are versioned under `v1/`, `v2/`, and so on.

- Existing released contracts must remain backward compatible.
- Breaking changes require a new major contract version.
- Every contract must have a stable identifier.
- Unknown fields are rejected unless explicitly allowed by the schema.

## Contract inventory

| Contract | Responsibility |
|---|---|
| Entity | Represents a uniquely identified entity |
| Source | Records the origin of information |
| Evidence | Supports or challenges an assertion |
| Assertion | Represents a claim about an entity |
| Relationship | Connects two entities |
| Observation | Records a time-bound measurement |

## Core principles

- Preserve source provenance.
- Distinguish observations, reported claims and inferences.
- Never merge identities solely because names match.
- Preserve temporal context.
- Do not treat missing information as negative evidence.
- Do not expose sensitive personal information through shared contracts.
- Keep reputation signals separate from search relevance.

## Validation

All contract files must be valid JSON and conform to JSON Schema
Draft 2020-12.

Format validation must be enabled by the consuming validator.
