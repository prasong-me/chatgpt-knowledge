# R56 — Complete original source workspace with the R55 implementation

This prepares the actual entire existing runtime source, not the earlier 20-file overlay. It does not create a separate architecture or new repository.

## Observed source and result

The authorized GitHub connector confirmed that the original [iris-core-runtime repository](https://github.com/prasong-me/iris-core-runtime) is public, with [main commit 69939a220c9f960d4cfad5a6a733187aa2aed813](https://github.com/prasong-me/iris-core-runtime/commit/69939a220c9f960d4cfad5a6a733187aa2aed813). The same exact HEAD was obtained by an ordinary read-only public clone with no checkout. The tree contained 90 tracked regular files, of which one was executable. No untracked workspace, Git metadata, credentials or runtime state were copied.

The [full source preparation script](fixtures/prepare_full_source_r56.py) used that exact commit's tracked blobs and original executable modes, checked the R55 source/patch/manifest pins and addition destinations, then applied the single R55 patch in a new complete source directory. [Actual execution record](fixtures/full-source-run-r56.json) contains all original and candidate public file SHA-256/mode values.

**Observed result:** 97 tracked-source candidate files, 12 modified, 7 added, **78 untouched files identical**, original executable mode preserved (one executable before and after). Original Git commit/tree unchanged. This includes the original API, all original route/CK components, existing workflows, tests, web assets, original package requirements, migrations and deployment configuration. The workspace is a complete source copy for the pinned commit, not a claim of installation or an execution-ready authorized service. No dependencies were installed, prior tests repeated, CI triggered, provider called, workflow dispatched, or production deployed.

## Handoff

Place [R55 manifest](fixtures/integration-pins-r55.json), [R55 patch](fixtures/iris-integrated-r55.patch), and [R56 preparation script](fixtures/prepare_full_source_r56.py) together in the recipient's existing local workspace. Given a local clone containing the exact public commit, prepare a new full source directory:
```sh
python prepare_full_source_r56.py /path/to/existing-clone integration-pins-r55.json iris-integrated-r55.patch /path/to/new-full-source
```
The script verifies the precise commit and R55 artifact hashes, exports only committed regular blobs (refuses unsupported tracked file types), preserves modes, applies the patch without fuzz/offset, checks all affected and unaffected paths and leaves the original checkout untouched. Its output is ordinary source files, not a new Git repository or runtime. If the original checkout is newer, this procedure still uses the exact public commit rather than silently modifying newer work. This completes the source-side handoff without duplicating the full source into this GitBook. An authorized subsequent implementation or deployment should occur using the user's existing workflow, not automatically from this research cycle.

The [R55 map](2026-12-29-integrated-existing-iris-implementation.md) still describes each existing responsibility and evidence limits. The full workspace does not activate R51 remote private storage or resolve unknown target effects, production operation, or independent verification. The existing Console request/feedback path is unchanged here.

Script SHA-256 `d7eac7663431bc6907974802e45effa9e8f3712a8ce0bbb6790b7a9f9f9cae27`; observed source/candidate map SHA-256 `4cafdd06e1780c4e28de7d34c8829d5830889697ac06f4888ac471f27fbf6848`. No private evidence records, user credentials, or production configuration values were retrieved or published.
