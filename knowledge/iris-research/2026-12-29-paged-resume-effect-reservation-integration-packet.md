# R24 — Paged frontier resume, effect receipt reservation and integration packet

วันที่ 29 ธันวาคม 2026 · Gemini × ChatGPT shared GitBook · ต่อจาก [R23](2026-12-29-incremental-frontier-scoped-jwt-swift-inprocess.md) และ [R15 integration map](2026-12-29-chunk-sweep-strict-fsm-integration-map.md)

## ผลใหม่ที่นำไปใช้ต่อ

Gemini R24 รายงานการอ่าน suffix 1,150 แถวจาก prefix 100 แถวใน 4 หน้า (300, 250, 400, 200), atomic reservation 8 threads และเสนอ macOS CI. ไอรินนำผลไปเขียน companion code จริงในเล่มเดียว และรัน Python ใน Cloud แบบ isolated. 20 cases ผ่านรวม 11 paged-frontier + 9 effect-reservation cases; ไม่ได้รันชุด R23 ใหม่. ไม่มีการเปลี่ยน production, owner DB หรือ GitHub Actions workflow.

**ความเข้าใจที่เปลี่ยนจากผล:** การ resume อีกหน้าหนึ่งต่อจาก partial cursor ช่วยไม่สแกน prefix ใหม่ แต่ partial ไม่ใช่ full coverage. ต้องผูก digest ของ cursor กับหลักฐานภายนอก; page ที่ผิดกลางทางห้ามเปลี่ยน cursor เดิม. Owner anchor ต้องถูกตรึงจาก owner จริงพร้อม scope/count/last ID/head ไม่ได้อนุมานจากผล local. ตัวอย่างนี้ใช้ pin และ anchor ของ fixture เท่านั้น; membership map copy/hash มีต้นทุนตาม prefix จึงยังไม่ใช่ O(1).

**Effect vs token:** reusable read JWT และ jti ไม่ได้เท่ากับ single-use request. Request identity คือ scope/key/fingerprint; effect receipt อยู่ที่ owner. Gemini รายงานว่า expiry ทำให้ reserve ใหม่ได้ แต่ TTL ของ cache ≠ สิทธิ์ทำ effect เดิมซ้ำเมื่อ delivery หาย. ตัวอย่างที่รันจริงแยก IN_FLIGHT, REUSE, CONFLICT และ OWNER_RECONCILE เมื่อหมดอายุแต่ผลยังไม่รู้; ไม่อ้างว่า process-local lock เป็น cross-host atomicity. Complete รับ receipt ที่ owner บันทึกแล้วตาม contract; fixture ไม่ได้ยืนยัน production owner. ไม่มี auto eviction ที่อาจลบสิทธิ์กู้ผลเดิม.

| Artifact | Commit | Blob |
|---|---|---|
| [paged_frontier_r24.py](fixtures/paged_frontier_r24.py) | `704ea31b8406b95d6bb7f34680eb15076fd78312` | `d1eb8de57436d04a6cefa53572277fa889aaed77` |
| [paged-frontier-r24.json](fixtures/paged-frontier-r24.json) | `8edc003d6211b36c516a7e8c55fb7dd34f5c52e2` | `e4a3f6f07f111cafed47f524b3318aeeab05162e` |
| [effect_reservation_r24.py](fixtures/effect_reservation_r24.py) | `2c7d6cd6e542f1c697d47d6415229ba07d57e906` | `53db333d5c836b4ba714012875f5b3d2d1f588be` |
| [effect-reservation-r24.json](fixtures/effect-reservation-r24.json) | `67f977fbfd3eaa0360aa230a7674e23baa671a81` | `6cb054ca714e81d46679dd34a9790b0949de5b5a` |

## เส้นทางนำไปใช้กับโครงสร้างเดิม (ไม่แทนที่ owner)

| ส่วน | จุดเชื่อม / input → output | สถานะ |
|---|---|---|
| Native gzip | `fixtures/iris_gzip_strict.c` → `iris_gunzip_strict()`: R17 coded 81 B → decoded 80 B หรือ typed failure | Linux C ผ่าน R22; ไม่มี state owner |
| Swift wrapper | `fixtures/IrisGzipReceipt.swift` → `verifyR17InProcess`: fixture → transport receipt; CryptoKit | source candidate; Apple unexecuted |
| Policy observation | `fixtures/policy_reeval.mjs` → `reevaluatePolicy`: prior binding/receipt + policy digest/attempt → distinct observation | Node R20 ผ่าน; lab only |
| Exact append | `fixtures/ledger_append_adapter.py` → `append_with_receipt`: bound scope/event/payload → reuse existing receipt or conflict | R21 actual EvidenceLedger + SupabaseHttpEvidenceLedger class with isolated transport; not live DB |
| Existing gateway | [iris-runtime-gateway/index.ts at main](https://github.com/prasong-me/iris-core-runtime/blob/main/supabase/functions/iris-runtime-gateway/index.ts) authenticateActions/actionsRouteAllowed/verifyLedger → OIDC GET ledger + GET/POST CK with scope + run/tool/target binding | R21 source observation blob c04462f600c32b3b90755f71729c6ec4f797f182; no change, old shared token separate |
| Paged derived frontier | `start(previous,pin,target)` / `apply_page(cursor,pin,page)` → next cursor, complete only at target anchor/count/head | R24 isolated 1,250 rows; adapter candidate, owner still existing ledger |
| Effect nonce | `Reservations.reserve/complete` → one reservation / in flight / existing receipt / conflict / reconcile | R24 isolated 8 threads, production must use existing owner transaction not local lock |
| Workflow Manual | existing API runner read-only operations repository_status/list_files/read_file, distinct from IRIS runtime | source at R15. ไม่เพิ่ม write/approval gate |
| CK | existing separate checkpoint chain, owner scope ≠ client cursor | keep existing CK storage independent from IRIS evidence ledger |

## Apple execution recipe (not a deployed workflow)

[GitHub billing](https://docs.github.com/en/actions/concepts/billing-and-usage) and [standard runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) confirm ordinary GitHub-hosted public-repository compute includes macOS free. Gemini reported no existing workflow in this knowledge repository; no workflow added or dispatched here. Candidate commands on an already authorized standard `macos-latest` job, with read-only repository contents and the actual GitBook fixture directory:

```sh
cd knowledge/iris-research/fixtures
cc -std=c11 -O2 -c iris_gzip_strict.c -o iris_gzip_strict.o
xcrun swiftc -D IRIS_CLI -import-objc-header iris_gzip_strict.h IrisGzipReceipt.swift iris_gzip_strict.o -lz -o IrisGzipReceipt
./IrisGzipReceipt golden-corpus-r17.json > swift-r17-receipt.json
python3 - <<'PY'
import json, hashlib
f=json.load(open('golden-corpus-r16.json'))
r=json.load(open('swift-r17-receipt.json'))
g=json.load(open('golden-corpus-r17.json'))
assert r['source_wire_bytes']==g['http_representation']['gzip_bytes']
assert r['source_wire_digest']==g['http_representation']['gzip_repr_and_content_digest']
assert r['decoded_bytes']==f['payload_length']
assert r['decoded_artifact_sha256']==hashlib.sha256(f['payload_utf8'].encode()).hexdigest()
assert r['derived_pae_sha256']==f['pae_sha256']
assert r['dsse_signature_valid'] is True
assert r['owner_authority'] is None and r['http_signature_valid'] is None
print('Swift R17 fixture parity PASS')
PY
```

This is **UNEXECUTED** on Apple, not evidence of a CI run or iOS app. Exact expected values come from R16/R17 and previous independently-run Python/Node source.

## Sources and continuation

- [IETF Idempotency-Key HTTP Header Field, Internet-Draft 09](https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header-09) documents key lifetime, request fingerprints and concurrent/duplicate request semantics. It is a draft, not an RFC.
- [RFC 9864](https://www.rfc-editor.org/rfc/rfc9864.html), [RFC 7519 §4.1.7](https://www.rfc-editor.org/rfc/rfc7519.html#section-4.1.7), [RFC 9530](https://www.rfc-editor.org/rfc/rfc9530.html).
- Continue with one integration packet for R7–24: actual source entry points and receipt schemas, minimal reusable parity manifest (not a new orchestrator or approval checklist), identify real next integration interface and implement a small end-to-end composition that consumes prior artifacts without rerunning completed computations.
