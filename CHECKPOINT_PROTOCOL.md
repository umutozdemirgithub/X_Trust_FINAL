# CHECKPOINT & TWO-REMOTE RECOVERY PROTOCOL

**Authoritative division:** GitHub stores source, code review, history and accepted SHA. Google Drive stores immutable build/evidence archives and master specification. They do not auto-mirror each other.

## Checkpoint publication contract
1. Check the working tree and test statuses on Windows. Record test commands, exit codes, system details and known SKIP/FAIL.
2. Confirm no secrets, tokens, raw private datasets, environment folders or generated build outputs are tracked. Use `.gitignore` and content checks.
3. Produce a deterministic source manifest with relative paths, bytes and SHA-256, plus a candidate ZIP and rollback/readme.
4. Commit to a phase branch, publish to GitHub and capture **full commit SHA and tree SHA**.
5. Upload named immutable candidate/evidence ZIPs to the designated Drive folder and record file IDs, sizes and SHA-256.
6. Independently verify that Drive manifests refer to the **same Git SHA and source manifest**; if mismatched, publish status `SYNC_INCOMPLETE`, not PASS.
7. Publish a final `checkpoint.json` and update `PROJECT_STATE.md` on GitHub. The checkpoint includes phase, status, Git SHA/tree, Drive IDs, SHA-256, acceptance outcomes, known risks and next step. Preserve history.
8. Promote to accepted only on independently verified Windows results and all critical gates green.

## Restore on another Windows computer
1. Install Git and a compatible verified Python runtime; clone the private repository using your own GitHub account.
2. Fetch the accepted commit/branch; verify `git rev-parse HEAD` equals `checkpoint.json.git_sha`; stop if not.
3. Download the referenced Drive artifacts and verify file SHA-256 using `Get-FileHash -Algorithm SHA256`; stop if mismatched.
4. Recreate venv and dependencies from locked dependencies. Do **not** copy `.venv`, `node_modules`, caches, Python binaries, compiled EXEs or OS-dependent paths between computers.
5. Run bootstrap and smoke tests; keep machine-specific local settings outside Git.
6. Start a fresh phase branch for changes and repeat the checkpoint contract. Before push, fetch and check for remote changes; never force-push.

## Failure/interrupt recovery
- `SYNC_INCOMPLETE`: one remote was updated but the other was not. Do not assert accepted or start a new phase. Reconcile remote SHA, artifacts, and manifests first.
- `PARTIAL` or `CANCELLED`: preserve evidence and last accepted commit, not speculative results.
- `FAILED`: preserve diagnostics, avoid overwriting the accepted baseline; restore via tag/commit after integrity verification.
- Acceptable state values: `NOT_STARTED`, `IN_PROGRESS`, `CANDIDATE`, `PASS`, `FAIL`, `CANCELLED`, `SYNC_INCOMPLETE`, `ACCEPTED`.

## Phase gating
S001B is blocked until S001A is independently accepted. A GitHub commit alone is not acceptance. A Drive ZIP alone is not acceptance.
