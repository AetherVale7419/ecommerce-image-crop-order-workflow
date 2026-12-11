"""Order media workflow for a small content-commerce service."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, base_url: str = "https://api.infrai.cc/v1") -> None:
        self.base_url = base_url
        self.key = os.environ["INFRAI_API_KEY"]
        self._created_buckets: set[str] = set()

    def request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        import requests

        for attempt in range(4):
            response = requests.request(
                method=method,
                url=f"{self.base_url}{path}",
                headers={"Authorization": f"Bearer {self.key}"},
                json=body,
                timeout=30,
            )
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 3:
                    retry_after = response.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            return envelope
        raise RuntimeError("request retry limit reached")

    def create_bucket(self, name: str) -> dict[str, Any]:
        result = self.request("POST", "/storage/bucket/create", {"name": name})
        self._created_buckets.add(name)
        return result

    def delete_bucket(self, name: str) -> dict[str, Any]:
        result = self.request("DELETE", f"/storage/bucket/delete/{name}", {})
        self._created_buckets.discard(name)
        return result

    def smart_crop(self, image: str, aspect: str) -> dict[str, Any]:
        return self.request("POST", "/image/smart_crop", {"image": image, "aspect": aspect})

    def presign_receipt(self, bucket: str, key: str) -> dict[str, Any]:
        return self.request(
            "POST",
            f"/storage/object/presign/{bucket}/{key}",
            {"op": "get", "expires_seconds": 900, "response_disposition": "inline"},
        )


@dataclass(frozen=True)
class Order:
    order_id: str
    source_image: str
    customer_email: str


@dataclass(frozen=True)
class OrderUpdate:
    order_id: str
    state: str
    image_urls: dict[str, str]
    receipt_url: str


def fulfill_order(order: Order, client: InfraiClient, bucket: str = "shop-media") -> OrderUpdate:
    client.create_bucket(bucket)
    image_urls = {
        aspect: client.smart_crop(order.source_image, aspect)["data"]["url"]
        for aspect in ("1:1", "3:4", "16:9")
    }
    receipt = client.presign_receipt(bucket, f"receipts/{order.order_id}.json")
    return OrderUpdate(
        order_id=order.order_id,
        state="fulfilled",
        image_urls=image_urls,
        receipt_url=receipt["data"]["url"],
    )
