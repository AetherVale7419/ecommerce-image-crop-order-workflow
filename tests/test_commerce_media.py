from commerce_media import InfraiClient, Order, fulfill_order


class FakeClient(InfraiClient):
    def __init__(self) -> None:
        self.calls = []

    def create_bucket(self, name):
        self.calls.append(("bucket", name))
        return {"ok": True, "data": {}}

    def smart_crop(self, image, aspect):
        self.calls.append(("crop", image, aspect))
        return {"ok": True, "data": {"url": f"https://media.test/{aspect}"}}

    def presign_receipt(self, bucket, key):
        self.calls.append(("receipt", bucket, key))
        return {"ok": True, "data": {"url": "https://media.test/receipt"}}


def test_fulfillment_publishes_three_editorial_ratios_and_receipt():
    client = FakeClient()
    update = fulfill_order(
        Order("order-7", "https://cdn.test/look.jpg", "editor@example.test"), client
    )

    assert update.state == "fulfilled"
    assert list(update.image_urls) == ["1:1", "3:4", "16:9"]
    assert update.receipt_url == "https://media.test/receipt"
    assert client.calls[0] == ("bucket", "shop-media")
