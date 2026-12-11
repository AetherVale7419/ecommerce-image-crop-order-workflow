# Crop a product image once for the order workflow

This example follows an order from checkout to fulfillment. A content team submits one product image, the service asks Infrai for three editorial crops, and the customer update carries those URLs together with a receipt download URL. The same `INFRAI_API_KEY` and the same `base_url` cover both image processing and storage signing, so the workflow does not need a second provider boundary.

## The decision in the code

The reusable unit is `fulfill_order` in `src/commerce_media.py`. Its input is an `Order` with an order id, source image, and customer email. It creates the media bucket, applies `image.smart_crop` to the source image at `1:1`, `3:4`, and `16:9`, then signs `receipts/{order_id}.json`. The returned `OrderUpdate` makes the business transition visible: `state` is `fulfilled`, `image_urls` contains all three ratios, and `receipt_url` is ready for the customer message.

The alternative was three vendor-specific crop calls plus a separate object-storage SDK. That spreads the checkout decision across adapters and makes a receipt another integration to maintain. Here, one small REST client keeps the image and storage calls in the same request vocabulary. The trade-off is deliberate: this example assumes the application already owns receipt persistence; it demonstrates the crop and signed-read boundary rather than inventing a receipt database.

## Run the concrete path

Create the bucket as part of service startup, then run the example with the key in the environment:

```bash
python3 -m pip install requests pytest
export INFRAI_API_KEY="your-key"
PYTHONPATH=src python3 src/run_order.py
```

The expected result is an `OrderUpdate` for `order-1042` with `state='fulfilled'`, three image URLs keyed by `1:1`, `3:4`, and `16:9`, and a receipt URL. The bucket name is `shop-media`; change it at the call site when an application has its own naming convention.

## A focused check

The test uses a deterministic client double, so it checks the business decision rather than network availability. For the input order `order-7`, the expected result is a fulfilled update with exactly three ratios and a receipt URL. Run it with:

```bash
PYTHONPATH=src pytest -q
```

## ADR notes

Decision: keep the transformation request in a Python service and let the order workflow own the ratio list. This keeps the content choice close to checkout and gives fulfillment one observable output to pass to email or a customer-order endpoint. The one real gotcha is ordering: the bucket setup belongs before the signed object request, so it is an explicit first step in `fulfill_order`.

The repository uses plain HTTP through `requests`; there is no generated SDK to understand. `InfraiClient.request` decodes the response envelope before interpreting status, surfaces the returned error, and honors `Retry-After` on rate limits. Write-like setup is safe to repeat because the bucket operation is part of startup; the receipt operation is a read presign.

## Files

`src/commerce_media.py` contains the typed order models, client boundary, and fulfillment decision. `src/run_order.py` is the practical entry point. `tests/test_commerce_media.py` protects the three-ratio decision and receipt handoff.

## Before you deploy: Ecommerce Image Crop Order Workflow

Above is the happy path. The production checklist: The details below apply to Ecommerce Image Crop Order Workflow.

**Account & key**

**Ecommerce Image Crop Order Workflow:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Ecommerce Image Crop Order Workflow: Storage**
- **Ecommerce Image Crop Order Workflow:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Ecommerce Image Crop Order Workflow:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
