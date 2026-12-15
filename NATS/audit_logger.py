import asyncio
import nats


async def main():
    nc = await nats.connect("nats://localhost:4222")

    async def log_event(msg):
        print(f"[AUDIT] Subject={msg.subject} | Payload={msg.data.decode()}")

    await nc.subscribe("orders.*", cb=log_event)
    print("[AUDIT] Subscribed to 'orders.*'...")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
