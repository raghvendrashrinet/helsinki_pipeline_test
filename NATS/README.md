# Hands-On NATS Messaging Project (Beginner Guide)

This guide walks you through setting up **NATS** from scratch and building a small Python event-driven project so you can see how asynchronous messaging works in practice.

Instead of services calling each other directly over HTTP, services send messages to **subjects** in NATS and listen for messages on subjects they care about.

<img width="1344" height="756" alt="image" src="https://github.com/user-attachments/assets/0a41c1fb-892b-4c6c-a5f6-3e645f987b24" />

---

## What You Will Learn & Build

You will build three small Python scripts talking through a local NATS server:

1. **`order_service.py` (Publisher):** Sends order events to the subject `orders.created`.
2. **`audit_logger.py` (Pub/Sub Subscriber):** Listens to `orders.*` (wildcard) and prints every order event independently.
3. **`broadcaster.py` (Queue Group Worker):** Joins queue group `broadcaster-workers` on `orders.created` so multiple instances share the work and **no single order is processed twice**.

---

### Step 1: Install and Start NATS

The fastest way to run NATS locally is with Docker. It starts a NATS server on port `4222` (client connections) and enables HTTP monitoring on port `8222`.

```bash
docker run -d --name nats-demo -p 4222:4222 -p 8222:8222 nats:latest -m 8222
```

How to verify: Open 
```
http://localhost:8222/varz in your browser (or run curl -s http://localhost:8222/varz | head).
```
You should see JSON server stats with a "server_id" and "version" field.

*Alternative if you do not use Docker: install the NATS CLI*

### Step 2: Set Up the Python Project Folder
Create a dedicated directory, set up a virtual environment, and install the official nats-py client library:
```
mkdir nats-hands-on
cd nats-hands-on
python3 -m venv venv
source venv/bin/activate
pip install nats-py
```
- How to verify:
  `Run python -c "import nats; print(nats.__version__)". It should print a version number with no import errors.`

### Step 3: Create the Queue Group Worker (broadcaster.py)

In NATS, when multiple workers subscribe to the same subject with the same queue name, NATS acts like a load balancer and delivers each message to only one active worker in that queue group.

Create `broadcaster.py`:
```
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
```
