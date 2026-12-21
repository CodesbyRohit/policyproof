# Optional Cloud evidence

The script uses Google's [documented LookupContext REST method](https://docs.cloud.google.com/knowledge-catalog/docs/reference/rest/v1/projects.locations/lookupContext) to make one bounded, read-only call for one existing Knowledge Catalog entry. No deployment, IAM change, API enablement, database query, or generated answer is performed. Run only on an authorized isolated event sandbox with an existing synthetic data entry, enabled API, and permissions, before any temporary event credits expire. If it fails, record the failure and use clearly labeled local fixtures; do not reconfigure billing or grant access as a workaround.

From the repository root, with an existing authenticated Cloud SDK session:

```bash
python .agents/skills/policyproof-release-check/scripts/lookup_context_evidence.py \
  --project "$GOOGLE_CLOUD_PROJECT" --location "$POLICYPROOF_LOCATION" \
  --entry "$POLICYPROOF_ENTRY"
```

Use a full entry name returned by Knowledge Catalog for the same project and location, not a display name or URL. The script prints only a small verification record: source label, capture time, and nonempty context character count. It does not print or persist access tokens, names, or retrieved context. If a stronger proof is requested, review the cloud response privately and capture only non-sensitive evidence with explicit approval. Context size is not a completeness guarantee.

Local mock tests, no network or cloud credentials:

```bash
python -B .agents/skills/policyproof-release-check/scripts/test_lookup_context_evidence.py
```
