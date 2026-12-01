# Public-surface consolidation and archival gate

## Scope of this local delivery

Two public repositories were located and copied for local work:

- `therealwindycity/real-windy-city-tv`: static source, reviewed public artifact, and limited Laramie pilot.
- `therealwindycity/real-windy-city-mcp`: read-only public MCP plus a separate local-stdio feedback admin.

The desired public family is the owner-approved `civic-newsroom-*` repositories plus the static civic archive/MCP pair. This delivery has **not** authenticated to either account, inventoried all repositories, selected a definitive Tier 4 list, altered `civic-newsroom-*`, archived/deleted repositories, pushed branches, opened PRs, changed Pages settings, or deployed production services. A name/pattern alone is insufficient to delete or archive a repository safely.

## Do before any remote change

1. Revoke any credentials pasted into chat or otherwise exposed. Rotate notification-relay topics/credentials from the old combined service and disable their old producers/consumers. Removing hardcoded relay use from this code does not revoke a relay or invalidate historical credentials.
2. Authenticate through an approved connector or a trusted interactive CLI session. Do not paste replacement tokens into chat, source files, URLs, command history or committed MCP settings.
3. Confirm the account, exact repository names, branch/PR scope, and permitted operations. Approval to read code does not authorize pushes, archival, visibility changes or deletion.
4. Inventory repositories, Pages deployments, domain/CNAME redirects, Actions schedules, webhooks, tokens, package releases, external hosts, and inbound links. Record a dependency owner for each live dataset. Preserve primary records and checksums.

## Proposed disposition (requires owner approval)

| Class | Proposed action | Gate |
|---|---|---|
| Reviewed `civic-newsroom-*` | Remain public and maintained | Verify actual names, data policy and deployment dependencies |
| `real-windy-city-tv` | Serve only the allowlisted `dist/` artifact | Review viewer simplification, attribution rules and source caveats |
| `real-windy-city-mcp` | Public read-only process; admin on private local stdio | Remove all old public-host credentials; switch connector to `/mcp` |
| Tier 4 monoliths | Prefer archive/read-only over deletion after dependency extraction | Exact repository list, snapshot checksums, redirects and explicit approval |
| Empty/placeholder shells | Remove promotion and disable unused hosting/jobs; consider archival | Confirm no unique records or active dependencies |
| Personal dossiers | Remove public site payloads and links now; plan historical cleanup separately | Policy review, exact files/fields, privacy review and explicit approval before destructive history changes |

The new site artifact excludes dossiers, nested off-site profile analytics, legacy foundry code, mock generators, admin code and credentials. The focused viewer retains primary source links, existing video/clip links, meetings, indexed ordinances, named vote records and coverage notes. Unsupported multi-lens, social-post and profile-ZIP generators are intentionally retired from this viewer; review that UI change before deployment.

## Deployment order and rollback

1. Build/test both repositories and run the cross-repository shared-rule/parity check.
2. Have a human review the source-linked Laramie vote extractions and legacy Cheyenne attribution/vote caveats. Legacy `noNames` extraction is not silently upgraded to verified truth.
3. Preview and approve the static `dist/` artifact. Change Pages to deploy **that artifact only**, not the repository root. Check representative old meeting/speaker/ordinance links and redirects (`#heated` → neutral events, `#osint` → meeting participants).
4. Deploy the public read-only MCP **without** repository credentials. Update connector URLs to `/mcp`. Keep the previous deployment disabled; do not roll back by re-enabling a credential-bearing public admin endpoint.
5. Configure private stdio admin separately with a new fine-grained token scoped only to a dedicated feedback repository. Use mocked writes until the owner explicitly approves an actual write test.
6. Disable old public endpoints, old static artifacts, relay subscriptions and obsolete scheduled jobs. Verify their absence, not just removal from navigation.
7. Only then archive the separately approved legacy repository list. Back up primary records without retaining unnecessary personal dossier material. Archival is not erasure: public raw URLs, history, forks and caches can remain accessible.

For rollback, retain the last **reviewed sanitized** static artifact and read-only MCP version. A reverted UI must not reintroduce dossiers, credential-bearing public tools or secret URL paths.

## Portability and cost claims

The Laramie pilot has real official minutes, selected items, named roll-call records and explicit missing-data limits. The same static source and MCP executable operate on it. This establishes a narrow **local data/viewer/MCP contract** demonstration only. It does not establish complete-city ingestion, reliable continuous operation, historical speaker-video portability, public production availability, cost ratios, or feature parity with Council Data Project. Measure record coverage, refresh success, egress, build minutes, storage and MCP hosting over a representative interval before making those claims.
