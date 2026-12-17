# Source Registry — Component Specification

**Module:** 2 — Data Platform
**Component:** Source Registry
**Status:** Design specification
**Version:** 1.0

## 1. Purpose

The Source Registry is the authoritative catalogue of data acquisition sources.

It records source identity, ownership, conditions, collection scope, frequency,
permissions, and operational status.

It determines whether a source is eligible for acquisition. It does not
retrieve content, execute connectors, or schedule collection jobs.

## 2. Responsibilities

The Source Registry must:

- Register and identify sources.
- Maintain source ownership and publisher information.
- Record applicable terms and access conditions.
- Define authorized collection scope.
- Record permitted acquisition methods.
- Define requested collection frequency.
- Maintain source approval and operational status.
- Expose source policies to connectors and the scheduler.
- Maintain an auditable history of changes.
- Support source suspension, retirement, and exclusion.

## 3. Separation of Concerns

| Component | Responsibility |
|---|---|
| Source Registry | Source catalogue and acquisition authorization |
| Connector | Source-specific retrieval implementation |
| Scheduler | Job scheduling and execution limits |
| Ingestion | Retrieved material validation and registration |
| Evidence | Provenance of material used to assess records |

A connector must not independently authorize a source.

A scheduler must not execute a collection job without checking the applicable
source policy.

## 4. Source Identity

Every registered source references a stable Module 1 Source identifier:

`urn:nosedive:source:<identifier>`

The existing `shared/contracts/v1/source.schema.json` remains the source
identity contract.

The registry must not redefine or silently modify that contract.

A registry entry is a separate governance record associated with a Source.

## 5. Registry Entry — Logical Data Model

The following fields define the initial logical model.

| Field | Type | Required | Description |
|---|---|---|---|
| registry_id | string | Yes | Stable registry entry identifier |
| source_id | string | Yes | Module 1 Source identifier |
| owner | object | Yes | Source owner or responsible publisher |
| source_type | string | Yes | Source classification |
| access_method | string | Yes | Authorized acquisition method |
| terms_reference | string | No | Terms or applicable policy reference |
| authorized_scope | object | Yes | Permitted collection boundaries |
| permissions | object | Yes | Acquisition permissions and restrictions |
| requested_frequency | string | Yes | Requested collection interval |
| status | string | Yes | Registry lifecycle status |
| reviewed_at | datetime | No | Most recent policy review |
| reviewed_by | string | No | Responsible reviewer |
| created_at | datetime | Yes | Registry entry creation |
| updated_at | datetime | Yes | Last modification |

This is a logical specification, not yet a JSON Schema or database migration.

## 6. Lifecycle

Registry entries use the following states:

- `draft`: Entry created but not submitted for approval.
- `pending_review`: Awaiting authorization review.
- `approved`: Eligible for acquisition within its approved policy.
- `suspended`: Temporarily prohibited from acquisition.
- `rejected`: Authorization was not granted.
- `retired`: No longer active.

Only an approved entry can authorize acquisition.

Suspension must take effect before subsequent collection operations.

Retired and rejected entries cannot be reactivated through ordinary
collection execution.

Reactivation requires an explicit review and approval process.

## 7. Authorization Policy

Approval must consider:

1. Source ownership and identity.
2. Legitimacy of the acquisition method.
3. Applicable terms and permissions.
4. Authorized collection scope.
5. Technical access restrictions.
6. Data categories involved.
7. Collection purpose.
8. Retention requirements.
9. Applicable correction or removal obligations.

The registry must never interpret public accessibility alone as blanket
authorization.

The registry must not authorize:

- Authentication bypass.
- Paywall circumvention.
- Access restriction circumvention.
- Collection of illegally disclosed material.
- Collection of credentials or secrets.
- Unauthorized collection of private medical or financial data.
- Unauthorized collection of precise location data or children's data.

Where authorization is uncertain, the source remains unapproved.

## 8. Collection Policy

Each approved source must have an explicit acquisition policy.

The policy must define:

- Permitted connector or acquisition method.
- Authorized resource scope.
- Applicable rate limits.
- Requested collection frequency.
- Applicable robots.txt rules.
- Applicable terms and restrictions.
- Retention requirements.
- Exclusion rules.

The registry defines policy boundaries.

The scheduler enforces execution frequency and rate limits.

Connectors enforce source-specific technical restrictions.

No component may expand the approved collection scope independently.

## 9. Internal Interfaces

The initial internal interface must support:

| Operation | Purpose |
|---|---|
| register_source | Create a registry entry |
| update_source | Modify permitted metadata or policy |
| submit_for_review | Request authorization review |
| approve_source | Approve an eligible source |
| reject_source | Reject an authorization request |
| suspend_source | Immediately prohibit further acquisition |
| retire_source | Permanently deactivate an entry |
| get_source | Retrieve one registry entry |
| list_sources | Search and filter registry entries |
| check_acquisition_permission | Evaluate whether an operation is allowed |

Authorization checks must return an explicit decision and reason.

A denied or uncertain decision must fail closed.

These are logical operations, not a commitment to a particular HTTP API
or database implementation.

## 10. Acquisition Authorization Response

A permission check should provide:

- `allowed`: Boolean decision.
- `source_id`: Source identifier.
- `registry_id`: Registry entry identifier.
- `decision_reason`: Explanation of the decision.
- `permitted_method`: Authorized acquisition method, when allowed.
- `scope`: Applicable collection boundaries.
- `policy_version`: Policy version used for the decision.
- `checked_at`: Decision timestamp.

The response must not expose credentials or confidential policy material
to unauthorized consumers.

## 11. Auditability

Every significant registry change must produce an auditable record.

Audit information must include:

- Registry entry identifier.
- Previous and new values where applicable.
- Action performed.
- Actor or responsible system.
- Timestamp.
- Reason for the change.
- Applicable policy version.

Approval, rejection, suspension, retirement, and permission changes must
always be auditable.

Audit history must not be silently overwritten.

## 12. Security and Access Control

Registry operations must use explicit permissions.

Initial logical roles:

- `registry_reader`: Read approved registry information.
- `registry_editor`: Create and modify draft entries.
- `registry_reviewer`: Review authorization requests.
- `registry_admin`: Manage exceptional lifecycle operations.

Approval must be separated from ordinary source registration.

Sensitive configuration and connector credentials must not be stored in
public registry metadata.

Secrets must be managed through a dedicated secure configuration mechanism.

## 13. Failure Behavior

The registry must fail closed.

If the authorization service is unavailable, connectors and schedulers
must not assume permission.

Unknown sources must be denied.

Expired or invalid policy information must not authorize acquisition.

Suspended sources must be blocked even if a previously scheduled job exists.

Authorization decisions must be re-evaluated before execution.

## 14. Testing Requirements

- [ ] Valid source registration.
- [ ] Duplicate source identifier rejection.
- [ ] Invalid source reference rejection.
- [ ] Draft sources cannot authorize acquisition.
- [ ] Pending sources cannot authorize acquisition.
- [ ] Approved sources respect their authorized scope.
- [ ] Suspended sources are denied.
- [ ] Rejected sources are denied.
- [ ] Retired sources are denied.
- [ ] Unknown sources are denied.
- [ ] Missing authorization fails closed.
- [ ] Unauthorized lifecycle transitions are rejected.
- [ ] Policy changes are auditable.
- [ ] Approval and suspension are auditable.
- [ ] Connectors cannot bypass registry decisions.
- [ ] Scheduler limits cannot exceed approved policy.
- [ ] Sensitive information is excluded from public responses and logs.

## 15. Implementation Boundary

This specification defines the Source Registry only.

It does not implement connectors, crawling, ingestion, extraction,
normalization, identity resolution, or indexing.

Those components consume registry decisions through explicit interfaces.

The initial implementation should remain modular within the existing
repository architecture.

Independent service deployment is not required.

## 16. Governing References

- Nosedive Technical Architecture v0.1, Section 09 — Data Platform and Ingestion.
- Nosedive Technical Architecture v0.1, Section 12 — APIs, Events, and Contracts.
- `docs/architecture/data-platform.md`.
- `docs/architecture/core-contracts.md`.
- `shared/contracts/v1/source.schema.json`.

The original technical specification remains the governing project reference.
