# GitHub Actions checks

The red check on commit `db6397e` came from the **ScamShield CI** workflow, not Vercel. [Original failed run](https://github.com/Manikanta-Achar/ScamShield-AI/actions/runs/47467137293).

Two checks failed while both container builds passed:

- Backend: 164 tests passed; the production multi-instance test correctly rejected the plaintext CI MongoDB URI. Local Atlas used TLS, which hid this CI-environment mismatch during local verification.
- Frontend: six API browser tests passed; the history-deletion test checked its counter before the asynchronous request completed on the Linux runner.

The corrected workflow generates a short-lived test CA and a certificate for loopback/localhost. The CI MongoDB replica set requires TLS, and PyMongo validates its certificate and hostname using that CA. Production TLS validation remains enforced. Test keys stay in the runner's temporary directory and are not printed or committed. No Atlas credentials or AWS inference are required by CI.

`backend/scripts/prepare_test_mongo_tls.py --github-env` exports only the test certificate paths and loopback TLS URI to later steps. `init_test_mongo.py` remains pinned to loopback port 27019 and uses `TEST_MONGO_CA_FILE` when provided. It cannot initialize an arbitrary Atlas cluster. Its original plaintext local-test mode remains available when no CA is provided; production tests require TLS.

The frontend regression now waits for the deletion confirmation dialog to close after the API completes before checking the counter and dashboard. It uses the application's completion state rather than an arbitrary delay. Official checkout/setup actions use their Node 24-compatible v7 releases, removing the Node 20 deprecation annotations.

## Check the corrected run

1. Open [ScamShield-AI on GitHub](https://github.com/Manikanta-Achar/ScamShield-AI).
2. Select **Actions**, then **ScamShield CI**.
3. Open the latest run for the CI fix commit. Older failed runs remain visible as history.
4. Wait for **frontend**, **backend**, **containers**, and **native-runtime** to finish with green checks.
5. If a check fails, open that job and expand its red step. Copy its error lines without credentials. The commit title alone is not an error message.

The workflow runs frontend unit checks/build/audit, Chrome regressions and API browser checks; backend dependency checks, TLS MongoDB initialization, Ruff, credential scanning, the full real-MongoDB test suite and the vulnerability audit; frontend/backend container builds; and a fresh locked uv core installation with runtime-import verification. The native-runtime job specifically guards against a deployed function missing `httpx` or another dependency.

After the latest GitHub checks pass, continue with the [separate Vercel deployment guide](vercel_deployment.md). The marked backend URL in `frontend/vercel.json` still needs the actual backend deployment origin before a frontend Vercel deployment. That configuration guard is separate from GitHub CI, which validates source with `npm run build`.
