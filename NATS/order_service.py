import asyncio
import json
import nats


async def main():
    nc = await nats.connect("nats://localhost:4222")
    items = ["Keyboard", "Monitor", "Mouse", "Webcam", "Headset", "Desk Lamp"]

    for idx, item in enumerate(items, start=1):
        payload = json.dumps({"order_id": idx, "item": item}).encode("utf-8")
        await nc.publish("orders.created", payload)
        print(f"[PUBLISHER] Published Order #{idx}: {item}")
        await asyncio.sleep(0.3)

    # Flush buffered messages cleanly before closing
    await nc.drain()


if __name__ == "__main__":
    asyncio.run(main())
