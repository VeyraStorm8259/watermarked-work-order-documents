# Watermarked work-order documents for field service

The decision is deliberately small: a document leaves the service only after its label records the work order, dispatch status, technician, and follow-up. The runnable path then sends the PDF to Infrai's `pdf.watermark` endpoint and asks the same Infrai key for a one-hour presigned download URL from storage. One key covers both capability groups, so the application has one credential boundary to configure.

## The code first

`src/watermark_service.py` contains the typed `WorkOrder`, the label decision, and the thin HTTP client. `src/run_watermark.py` supplies a concrete dispatch record and prints the resulting link. The client decodes the `{ok, data, error, metadata}` envelope before interpreting the HTTP status, and backs off on rate limiting.

The run uses an existing storage bucket so it does not create persistent infrastructure that this API cannot delete. Set `INFRAI_API_KEY` and `INFRAI_BUCKET` to an existing bucket, place a local `sample.pdf` beside the command, and run:

```bash
export INFRAI_API_KEY="your-key"
export INFRAI_BUCKET="your-existing-bucket"
python3 src/run_watermark.py
```

The expected result is a printed `WO-1042` record with a URL that expires after one hour. The service's two calls use the same base URL and the same environment key: PDF watermarking produces the protected copy, while storage presigning provides the external handoff.

## The migration boundary

This example is a focused replacement for a `pypdf` or in-house watermark step. Keep the incumbent document creation and dispatch system around the call boundary during migration, then switch the outbound handoff to `share_work_order`. A practical cutover checklist is: compare a sample of rendered pages, verify the label against the dispatch record, confirm the link expires, and watch one complete technician follow-up cycle. Rollback is to route the handoff back to the incumbent writer while retaining the original work-order record.

## Local proof

The deterministic business test names its input (`WO-7`, `awaiting_parts`, technician `Lee`, and the follow-up) and expects all four values in the label. Run it with:

```bash
python3 -m pytest -q tests/test_watermark_service.py
```

No SDK is required: the example uses explicit HTTP methods, an environment-provided bearer key, and the public request shapes directly.

## Before you deploy: Watermarked Work Order Documents

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Watermarked Work Order Documents.

**Account & key**

**Watermarked Work Order Documents:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Watermarked Work Order Documents: Storage**
- **Watermarked Work Order Documents:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Watermarked Work Order Documents:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.

**Watermarked Work Order Documents: PDF**
- **Watermarked Work Order Documents:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
