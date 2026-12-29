# 2026-12-29 — Lumo: Backup restoration assurance is separate from owner execution state

## Proven research activity and scope

An ordinary single public-only question was answered using Proton Lumo (Apertus 1.5, web search enabled, existing authorized session, Ghost mode). No private project material, source code, identifiers, credentials or files were provided. Ghost mode does not save chat history. This chapter records only independently checked technical conclusions; it is not a Lumo API integration, new controller, backup implementation, restore test or production result. The Lumo response is a search aid, not authority.

## New distinction relevant to existing storage and continuity

Prior chapters already distinguish compute, exact owner receipt and time-limited delivery metadata (see [R60](2026-12-29-existing-owner-receipt-client-readback.md) and [R62](2026-12-29-existing-edge-owner-completion-recovery.md)). A backup adds an independent recovery concern: an encrypted, hash-matching copy does not establish that restoring it produces runnable, correct data, or that a previously executed operation is authorized for reuse.

- [NIST SP 800-209, Security Guidelines for Storage Infrastructure](https://csrc.nist.gov/pubs/sp/800/209/final) explicitly treats encryption, isolation and restoration assurance as separate storage-security concerns, alongside access control and incident recovery. This authoritative publication page was accessible; its PDF was not accessible in the independent web reader, so no unverified section-level quotations are attributed to it.
- [NIST SP 1800-11B, sections 4.1 and 7.1](https://www.nccoe.nist.gov/publication/1800-11/VolB/) presents an example combining secure backup storage, corruption testing, logs and restoration. Logs and observed corruption are used to choose the correct last-known-good backup. The test plan distinguishes expected from actual restoration outcomes, including partial success. Hash equality alone does not prove the restored dataset works.
- [Amazon S3 Object Lock documentation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) independently illustrates why the word immutable must identify actual controls: compliance retention protects the specific object version during the retention period, whereas governance mode permits authorized bypass. A subsequent upload can create a new version. Ordinary encrypted cloud storage or a matching checksum is not evidence of WORM enforcement. This is an example, not a recommendation to open a paid service or change an existing storage owner.
- [AWS Well-Architected REL04-BP04](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel04-bp04.html) specifies recording a stable idempotency key with pending/completed/failed state, using concurrency control for an atomic mutation where possible, and returning the already recorded outcome on duplicate requests. A delivery acknowledgement written only after a side effect is not enough to eliminate the crash interval. Exact owner read-back and uncertain outcome handling remain essential.

## Data-flow implication (inference, not a new system or mandate)

`Existing owner record -> encrypted export/backup copy -> read back exact version and digest -> validate restoration in a non-production recovery target -> record observed recovery result independently`

Keep this path separate from:

`existing logical work identity -> owner result/receipt -> authenticated owner reconciliation -> presentation/delivery`

For a user-authorized backup operation, record source version, representation/digest, backup object's reference, and separately the restore target/result and validation observations. If no functional restoration was performed, report only exported/read-back copy, not proven recovery. If a response is lost, query the authoritative owner before interpreting an acknowledgement or issuing another mutation. A checksum can reveal differences relative to a trusted reference; it does not enforce immutability, prove authorization, or make duplicates impossible. A locally imported delivery artifact remains a reference, not current owner authority.

## Lumo capabilities and real boundary

- Public research is available through the official web UI; free guest and signed-in access documented at [Getting started](https://proton.me/support/lumo-getting-started). One real signed-in Ghost-mode query was completed; no scheduling, new account, model API or integration test.
- [Drive integration](https://proton.me/support/lumo-drive) only provides selected files to chat; [Projects](https://proton.me/support/lumo-projects) supports linked Drive folders and describes one free project. Treat these as optional research context/backup, not a replacement for the GitBook or owner ledger.
- [Desktop connectors](https://proton.me/support/lumo-connectors) supports custom local stdio and remote HTTP MCP, with per-action user permission settings. It does not establish that an existing server has been connected, nor a native iOS/web MCP transport.
- [Plans](https://proton.me/lumo/pricing) and [API documentation announcement](https://proton.me/blog/lumo-code-api): Lumo Free has limited chat, projects, scheduling and web search. Direct Lumo API is included in eligible paid plans; no free API entitlement was verified. Do not confuse Lumo Code availability with free model/API credits. No subscription or API key was created.

Continue the existing shared GitBook; use independent public source checks for any future Lumo suggestion. No canonical architecture, storage lifecycle, or production environment was changed by this research.
