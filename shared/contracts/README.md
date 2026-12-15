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
| Evidence | Records a source-linked artifact used to assess claims |
| Assertion | Represents a claim about an entity |
| Relationship | Connects two entities |
| Observation | Records a time-bound measurement |

## Evidence associations

Assertions, relationships and observations associate evidence through
`evidence_links`. Each link contains an `evidence_id` and a `stance`:

- `supports`: the evidence supports the associated claim or record.
- `contradicts`: the evidence challenges the associated claim or record.
- `contextual`: the evidence provides relevant context without directly
  supporting or contradicting it.
- `unclear`: the evidence's relevance or direction is undetermined.

The stance belongs to the evidence association, not to the Evidence record.
The same evidence may have different stances when linked to different records.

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
