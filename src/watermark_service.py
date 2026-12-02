"""Watermark and publish one field-service work order document."""

from __future__ import annotations

import base64
import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An API envelope reported a business error."""


@dataclass(frozen=True)
class WorkOrder:
    work_order_id: str
    dispatch_status: str
    technician: str
    follow_up: str


def watermark_label(order: WorkOrder) -> str:
    """Return the audit label that belongs on an externally shared copy."""
    return f"WO {order.work_order_id} | {order.dispatch_status} | {order.technician} | {order.follow_up}"


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        for attempt in range(4):
            request = Request(
                self.base_url + path,
                data=payload,
                method=method,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
            )
            try:
                with urlopen(request, timeout=30) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                if attempt == 3:
                    raise InfraiError(str(error)) from error
                time.sleep(2**attempt)
                continue

            if status == 429 and attempt < 3:
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                detail = envelope.get("error", {})
                raise InfraiError(f"{detail}: HTTP {status}")
            return envelope
        raise InfraiError("request retry limit reached")

    def watermark_pdf(self, pdf_bytes: bytes, label: str) -> dict[str, Any]:
        # The domain call represented here is infrai.pdf.watermark.
        return self.request(
            "POST",
            "/v1/pdf/watermark",
            {"pdf": base64.b64encode(pdf_bytes).decode("ascii"), "text": label, "opacity": 0.35, "position": "bottom-right"},
        )

    def upload(self, url: str, pdf_bytes: bytes) -> None:
        request = Request(url, data=pdf_bytes, method="PUT", headers={"Content-Type": "application/pdf"})
        with urlopen(request, timeout=30):
            pass

    def put_link(self, bucket: str, key: str) -> str:
        envelope = self.request(
            "POST",
            f"/v1/storage/object/presign/{bucket}/{key}",
            {"op": "put", "content_type": "application/pdf"},
        )
        return str(envelope["data"]["url"])

    def publish_link(self, bucket: str, key: str) -> str:
        envelope = self.request(
            "POST",
            f"/v1/storage/object/presign/{bucket}/{key}",
            {"op": "get", "expires_seconds": 3600, "response_disposition": "attachment"},
        )
        return str(envelope["data"]["url"])


def share_work_order(order: WorkOrder, pdf_bytes: bytes, client: InfraiClient, bucket: str) -> dict[str, str]:
    """Create the watermarked artifact in an existing bucket and return its link."""
    key = f"work-orders/{order.work_order_id}-{uuid.uuid4().hex}.pdf"
    watermark = client.watermark_pdf(pdf_bytes, watermark_label(order))
    encoded_pdf = watermark["data"].get("pdf")
    if not encoded_pdf:
        raise InfraiError("watermark response did not include data.pdf")
    client.upload(client.put_link(bucket, key), base64.b64decode(encoded_pdf))
    return {"work_order_id": order.work_order_id, "share_url": client.publish_link(bucket, key)}


def client_from_environment() -> InfraiClient:
    key = os.environ.get("INFRAI_API_KEY")
    if not key:
        raise SystemExit("Set INFRAI_API_KEY before running the example")
    return InfraiClient(key)
