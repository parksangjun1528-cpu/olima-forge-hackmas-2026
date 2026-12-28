# OLIMA Forge | Configurable R5 worker review

**PRIVATE REVIEW ONLY. Actual live configuration of the adaptation remains HOLD.** No external service is contacted by the supplied tests. The current files are an adaptation of the security-relevant R5 worker and a synthetic example, not a claim that these bytes ran on Fly.

## Reproduce the offline checks
Python 3.10+ standard library only:

    python -B test_review.py

A temporary, expiring synthetic grant is constructed in the test, then the real CLI reads the explicitly hashed synthetic configuration and contents file. Output is PASS_OFFLINE_PLAN_ONLY, one fixture transport call, zero proven live connectors; no engine/model/provider write/dispatch.

## Reviewer-owned configuration
The actual R5 worker used a preselected read-only GitHub Custom API connector, fixed internal gateway, a pinned manifest commit, body and manifest/blob hashes, exact typed route hash and bounded one-read authority. The adaptation preserves those constraints but makes the per-run identity and proof pins configurable. It does not discover endpoints dynamically. It is not an independent owner-authentication mechanism: a matching hash alone cannot authorize a user or prove a connector is connected.

For an independent future live test, a reviewer must first obtain explicit permission for their own repository, exact connector and bounded run. Use a read-only Custom API connector scoped to the intended GitHub repository and confirm its current allowed metadata and exact upstream route; independently verify a previously trusted successful pinned gateway read. Do not copy the synthetic proof pins as live evidence. Use an external controller to validate current exact allowed connector metadata, free/cost limits, cold state, prior proof, immutable config and one-use owner-authorized claim; preserve evidence and stop cold. This private review does not supply or test the live host controller.

Create an immutable configuration using the same exact fields as synthetic_config.json: job ID, connector ID, owner, repository, immutable 40-hex commit, Git blob SHA-1, manifest raw SHA-256, canonical typed-route SHA-256, planner-source SHA-256, freshly observed host connector metadata SHA-256, and the externally validated prior gateway proof SHA-256. Hash the exact config bytes with SHA-256. Use a separate grant with schema forge.sprite.agent.authority.r5.v1, exact matching fields and config_sha256, mode LIVE_CANDIDATE, scope READ_ONLY_FIXED_GATEWAY_PINNED_MANIFEST_TO_TYPED_PLAN, max_gets 1, max_find_commands 0, max_cost_usd 0, UTC issued/expires with <=120s interval. Hash its exact bytes. Do not treat a self-generated grant as owner authentication.

The worker interface is:

    python -B agent_review.py --config CONFIG --config-sha256 CONFIG_HASH --authority GRANT --authority-sha256 GRANT_HASH --live-approved

This command is documented for review only; do not run it without the external controller and genuine authorization above. On Linux it uses a hard 15s timer, one fixed GET with no redirects or credential header, max 64KiB response and <=16KiB decoded manifest; no fallback or provider write. A successful worker receipt still requires external provenance/authorization verification. The adaptation narrows the manifest to the actually used typed-route v2 format; the older example route is not supported.

## Scope of verification
The original actual R5 worker private run succeeded in its specific connector-to-typed-handoff scope (see separate sanitized evidence card). That result does not validate this configurable adaptation's live or host-controller behavior. Ten parser/transport function ASTs were verified identical across the original and this adaptation; configuration, grant and route binding were changed and tested locally, not formally proven equivalent. No complete native planner/LLM/engine execution or autonomous persistence is claimed. The publication/official submission, real reviewer deployment and public package adequacy remain HOLD pending approval and independent release review.
