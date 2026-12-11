from commerce_media import InfraiClient, Order, fulfill_order


def main() -> None:
    bucket = "shop-media"
    order = Order(
        order_id="order-1042",
        source_image={"base64": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="},
        customer_email="buyer@example.test",
    )
    client = InfraiClient()
    try:
        update = fulfill_order(order, client, bucket=bucket)
        print(update)
    finally:
        if bucket in client._created_buckets:
            client.delete_bucket(bucket)


if __name__ == "__main__":
    main()
