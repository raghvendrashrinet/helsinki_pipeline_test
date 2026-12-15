import asyncio
import json
import os
import nats

WORKER_ID = os.getenv("WORKER_ID", "worker-1")


async def main():
    nc = await nats.connect("nats://localhost:4222")

    async def handle_order(msg):
        data = json.loads(msg.data.decode())
        print(f"[{WORKER_ID}] Sent notification for Order #{data['order_id']} ({data['item']})")

    # Joining queue="broadcaster-workers" ensures only ONE replica gets each message
    await nc.subscribe("orders.created", queue="broadcaster-workers", cb=handle_order)
    print(f"[{WORKER_ID}] Listening on 'orders.created' in queue 'broadcaster-workers'...")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
