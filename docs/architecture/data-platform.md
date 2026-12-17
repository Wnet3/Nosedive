# Data Platform Architecture

**Module:** 2 — Data Platform
**Status:** Architecture baseline
**Version:** 1.0

## 1. Purpose

The Data Platform is the controlled data acquisition, processing, quality, and
provenance foundation that supplies Nosedive's specialized engines.

It is responsible for transforming authorized source material into validated,
traceable, reusable data.

It is not an unrestricted web collection system. Acquisition must be governed
by source permissions, technical restrictions, documented purposes, and data
retention policies.

## 2. Architectural Principles

- Authorized acquisition only.
- Explicit source ownership, permissions, and collection policies.
- End-to-end provenance and traceability.
- Reproducible and idempotent processing.
- Strict separation between raw, extracted, normalized, and derived data.
- Conservative identity resolution with explicit ambiguity handling.
- Quality and source diversity take precedence over raw collection volume.
- Versioned contracts between modules.
- Modular implementation without premature microservice separation.
- Storage and infrastructure technologies remain replaceable.

## 3. Logical Components

### 3.1 Source Registry

Maintains the authoritative catalogue of acquisition sources.

Responsibilities:
- Source identity and classification.
- Publisher or owner information.
- Source type and access method.
- Terms, permissions, and restrictions.
- Authorized collection scope.
- Collection frequency and limits.
- Reliability and quality metadata.
- Active, suspended, or excluded status.

A source must be registered and approved before its connector is activated.

### 3.2 Connectors

Provide controlled adapters for authorized sources.

Initial connector categories:
- Public APIs.
- Public feeds.
- Authorized public web pages.
- Files and documents.
- Licensed datasets.
- Official public records.

Each connector must implement:
- Source-specific configuration.
- Authentication where explicitly authorized.
- Request and rate limits.
- Structured error handling.
- Retrieval timestamps.
- Provenance metadata.
- Retry and exclusion behavior.

Connectors must not bypass authentication, paywalls, access restrictions,
or technical protection mechanisms.

### 3.3 Scheduler and Crawler

Controls when and how acquisition jobs execute.

Responsibilities:
- Scheduling and prioritization.
- Rate limiting.
- Respecting source-specific policies.
- Job state and execution history.
- Retry scheduling.
- Failure handling.
- Resumption after interruption.

The scheduler must prevent uncontrolled or duplicate acquisition.

### 3.4 Ingestion

Receives retrieved material and creates a traceable ingestion record.

Responsibilities:
- Format validation.
- Retrieval timestamp recording.
- Content fingerprint generation.
- Duplicate detection.
- Source association.
- Ingestion status tracking.
- Error classification.

Ingestion must preserve the original authorized material or an appropriate
reference to it, subject to licensing and retention restrictions.

### 3.5 Extraction

Transforms ingested material into structured candidates.

Potential extraction targets:
- Text and metadata.
- Tables and structured records.
- Entity candidates.
- Claims and assertions.
- Events.
- Dates and temporal references.

Extraction output must retain references to its originating material.

Automated extraction produces candidates, not automatically verified facts.

### 3.6 Normalization

Transforms extracted candidates into consistent internal representations.

Responsibilities:
- Language identification.
- Date and time normalization.
- Name normalization.
- Unit normalization.
- Category mapping.
- Structural validation.
- Canonical representation.

Normalization must not erase the original source values or their context.

### 3.7 Identity Resolution

Evaluates whether entity candidates refer to existing entities.

Resolution signals may include:
- Explicit public identifiers.
- Official organizational associations.
- Publicly documented roles.
- Official links.
- Temporal consistency.

Rules:
- Names alone are insufficient for automatic merging.
- Ambiguous candidates remain unresolved.
- Candidate matches and their justifications are retained.
- Confidence and decision history are recorded.
- Human review is available for ambiguous cases.
- Incorrect merges must be reversible without losing provenance.

### 3.8 Deduplication

Detects repeated or equivalent records at different processing stages.

Deduplication must distinguish:
- Exact duplicate material.
- Equivalent representations.
- Repeated observations.
- Distinct publications describing the same event.
- Similar but independent claims.

Deduplication must never destroy independent source provenance.

### 3.9 Evidence and Quality

Maintains the traceability and quality controls associated with extracted data.

Responsibilities:
- Source-to-record provenance.
- Evidence validation.
- Corroboration tracking.
- Contradiction tracking.
- Quality assessment.
- Processing history.
- Audit records.

A disputed or contradicted claim must not silently become an established fact.

Quality assessments must remain explainable and must not be confused with
the truth of a claim.

### 3.10 Indexing

Publishes validated data to downstream retrieval systems.

Potential indexing targets:
- Lexical search.
- Semantic search.
- Entity indexes.
- Event and temporal indexes.
- Knowledge graph indexes.

Indexing is a downstream projection. It must not become the authoritative
record of source material or evidence.

Index updates must be repeatable and recoverable.

## 4. Data Processing Lifecycle

The logical processing sequence is:

1. Source registration and authorization.
2. Connector execution.
3. Scheduled retrieval.
4. Ingestion and fingerprinting.
5. Extraction.
6. Normalization.
7. Deduplication.
8. Identity resolution.
9. Evidence association and quality assessment.
10. Validation and publication.
11. Downstream indexing.

Processing stages must expose explicit states and failure outcomes.

A failed stage must not silently publish incomplete or invalid data.

## 5. Data Classification and Storage Boundaries

The platform distinguishes:

| Data class | Description |
|---|---|
| Source material | Authorized retrieved content or permitted references |
| Extracted data | Structured candidates derived from source material |
| Normalized data | Validated canonical representations |
| Evidence records | Traceable material supporting or challenging records |
| Derived data | Enriched, calculated, or model-generated outputs |
| Index projections | Search and retrieval representations |

These classes must remain logically distinguishable.

Storage policies must account for:
- Source licensing.
- Retention requirements.
- Deletion and correction requests.
- Access restrictions.
- Data residency where applicable.
- Separation of third-party content and Nosedive-generated data.

Specific database and storage technologies are not fixed by this document.

## 6. Module 1 Contract Integration

The Data Platform builds on the versioned contracts established in
`shared/contracts/v1/`.

| Contract | Data Platform responsibility |
|---|---|
| Source | Source registry and source identity |
| Entity | Canonical entity references |
| Evidence | Source-linked evidence records |
| Assertion | Structured claims and extracted facts |
| Relationship | Documented entity relationships |
| Observation | Measurements and time-bound observations |

Evidence associations use `evidence_links` and their contextual stance.

The platform must preserve the distinction between an evidence record and
its relationship to an assertion, relationship, or observation.

The current contracts do not yet define every ingestion document, job,
connector, or processing event. Additional contracts must be introduced
through explicit versioned changes when those interfaces are implemented.

## 7. Internal Events and Interfaces

The platform should expose stable internal interfaces and versioned events.

Candidate events include:

- `source.discovered`
- `source.fetch.completed`
- `document.ingested`
- `document.normalized`
- `entity.candidate.created`
- `entity.resolution.review_required`
- `entity.resolution.confirmed`
- `evidence.extracted`
- `evidence.conflict.detected`
- `index.document.updated`

Events must carry stable identifiers, timestamps, version information,
and references to relevant records.

Sensitive content and secrets must not be exposed in event payloads or logs.

## 8. Security, Privacy, and Acquisition Governance

Every acquisition operation must have:
- An authorized source and method.
- A documented purpose.
- A defined collection scope.
- Applicable access and rate-limit rules.
- A retention policy.
- An auditable execution history.

The platform must not collect:
- Illegally disclosed data.
- Credentials or secrets.
- Private medical or financial data.
- Precise location data.
- Children's data.

It must not bypass authentication, paywalls, access restrictions, or
technical protections.

Collection, derived data, models, and third-party content must remain
distinguishable to respect their respective permissions and licenses.

Correction, removal, and applicable withdrawal mechanisms must be supported.

## 9. Reliability and Observability

Every processing stage must expose operational status.

Required observability dimensions:
- Job execution status.
- Processing latency.
- Throughput.
- Retry and failure rates.
- Duplicate detection rates.
- Validation failures.
- Source availability.
- Data freshness.
- Processing backlog.

Logs must be structured and must not expose sensitive data.

Failures must be diagnosable and recoverable without uncontrolled
reprocessing or loss of provenance.

## 10. Deployment Architecture

The initial implementation follows a modular backend architecture.

Logical components are separated in code and communicate through explicit
interfaces.

Long-running acquisition and processing tasks may execute in separate
workers.

A component may become an independently deployable service only when
measured operational or scaling requirements justify that decision.

No microservice-per-directory requirement is imposed.

## 11. Implementation Boundaries

Module 2 establishes the data acquisition and processing foundation.

It does not implement the complete Search Engine, Entity Intelligence,
Knowledge Graph, AI Platform, Compare Engine, or Reputation Engine.

Those modules consume validated data through stable interfaces.

Technology choices for databases, event infrastructure, search indexes,
vector storage, graph storage, and orchestration remain subject to
architecture decisions and measured requirements.

## 12. Module 2 Acceptance Criteria

The module is accepted only when:

- [ ] Source registry rules and source policies are documented.
- [ ] At least one authorized connector works end to end.
- [ ] Acquisition limits and exclusion rules are enforced.
- [ ] Ingestion is repeatable and handles duplicate material.
- [ ] Processing failures and retries are controlled.
- [ ] Raw and normalized data remain distinguishable.
- [ ] Extracted records preserve source provenance.
- [ ] Identity resolution preserves ambiguous candidates.
- [ ] Incorrect identity merges can be reversed.
- [ ] Evidence associations comply with Module 1 contracts.
- [ ] Quality checks and audit history are available.
- [ ] Downstream indexing has a defined interface.
- [ ] Security and retention policies are enforced.
- [ ] Automated tests cover contracts, integration, failures, and security.
- [ ] Documentation and operational procedures are complete.

## 13. Governing Reference

This document is based on the Nosedive Technical Architecture v0.1,
particularly:

- Section 04 — Target Logical Architecture.
- Section 09 — Data Platform and Ingestion.
- Section 12 — APIs, Events, and Contracts.
- Section 13 — Open Source Repository Structure.
- Section 14 — Construction Order and Milestones.
- Section 17 — Open Decisions and Success Criteria.

The original project specification remains the governing product reference.
This document defines the technical architecture for Module 2 and does not
reduce the original product scope.
