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
- How to verify:
  `Run WORKER_ID=test-1 python broadcaster.py`.
  It should print the listening message and stay running without exiting. Press Ctrl+C when done testing.

  ### Step 4: Create the Pub/Sub Subscriber (audit_logger.py)
  When a subscriber does not specify a queue group, it uses standard `Publish–Subscribe (Pub/Sub)`: it receives its own copy of matching messages. Using `* in orders.*` is a wildcard matching a single token after orders. (such as orders.created or orders.updated).

Create `audit_logger.py`:
```python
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
```
- How to verify:
`Run python audit_logger.py`.

It should print [AUDIT] Subscribed to 'orders.*'... and wait for events. Press Ctrl+C when done testing.

### Step 5: Create the Publisher (order_service.py)
The publisher connects to NATS and publishes JSON payloads to orders.created. Notice that order_service.py does not know or care how many subscribers are listening or what they do with the message.

Create `order_service.py:`
```python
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
```
- How to verify:  
  With NATS running, `run python order_service.py`. It should print all 6 published orders and exit cleanly.

### Step 6: Run the Full Demo and Observe Behavior
Open 4 terminals inside nats-hands-on with your virtual environment activated (source venv/bin/activate):

- Terminal 1: WORKER_ID=replica-1 python broadcaster.py

- Terminal 2: WORKER_ID=replica-2 python broadcaster.py

- Terminal 3: python audit_logger.py

- Terminal 4: python order_service.py

What You Should See
- `Terminal 3 `(audit_logger.py) prints all 6 orders (Pub/Sub fan-out).

- `Terminals 1 & 2 `(broadcaster.py) split the 6 orders between them (for example, 3 on replica-1 and 3 on replica-2) with no duplicate order IDs (Queue Group load balancing).

**Experiment: Core NATS Ephemeral Delivery**
Stop `Terminals 1, 2, and 3 (Ctrl+C)`, run python `order_service.py` in Terminal 4,   
and then restart audit_logger.py in Terminal 3. Those missed orders will not appear—by default, Core NATS uses at-most-once delivery and does not store messages when no subscriber is active. (Persistence and replay require JetStream.)


### Step 7: Clean Up
When you are finished experimenting, stop and remove the NATS container:
```
docker rm -f nats-demo
```
- How to verify:
Run `docker ps -a --filter "name=nats-demo"`. The output should show no nats-demo container.
```
Here is a complete, beginner-friendly `README.md` for your hands-on [NATS](https://docs.nats.io/) project. It starts right at installing [NATS](https://docs.nats.io/) and walks through every concept—subjects, publish–subscribe, queue groups, and ephemeral delivery—with clear explanations and verification checks at each step.

```markdown
# Hands-On NATS Messaging Project (Beginner Guide)

This guide walks you through setting up **NATS** from scratch and building a small Python event-driven project so you can see how asynchronous messaging works in practice.

Instead of services calling each other directly over HTTP, services send messages to **subjects** in NATS and listen for messages on subjects they care about.

---

## What You Will Learn & Build

You will build three small Python scripts talking through a local NATS server:

1. **`order_service.py` (Publisher):** Sends order events to the subject `orders.created`.
2. **`audit_logger.py` (Pub/Sub Subscriber):** Listens to `orders.*` (wildcard) and prints every order event independently.
3. **`broadcaster.py` (Queue Group Worker):** Joins queue group `broadcaster-workers` on `orders.created` so multiple instances share the work and **no single order is processed twice**.

---

## Step 1: Install and Start NATS

The fastest way to run NATS locally is with Docker. It starts a NATS server on port `4222` (client connections) and enables HTTP monitoring on port `8222`.

```bash
docker run -d --name nats-demo -p 4222:4222 -p 8222:8222 nats:latest -m 8222

```

* **How to verify:** Open `http://localhost:8222/varz` in your browser (or run `curl -s http://localhost:8222/varz | head`). You should see JSON server stats with a `"server_id"` and `"version"` field.

*(Alternative if you do not use Docker: install the NATS CLI / server binary from the official NATS documentation and run `nats-server -m 8222`.)*

---

## Step 2: Set Up the Python Project Folder

Create a dedicated directory, set up a virtual environment, and install the official `nats-py` client library:

```bash
mkdir nats-hands-on
cd nats-hands-on
python3 -m venv venv
source venv/bin/activate
pip install nats-py

```

* **How to verify:** Run `python -c "import nats; print(nats.__version__)"`. It should print a version number with no import errors.

---

## Step 3: Create the Queue Group Worker (`broadcaster.py`)

In NATS, when multiple workers subscribe to the same subject **with the same `queue` name**, NATS acts like a load balancer and delivers each message to **only one** active worker in that queue group.

Create `broadcaster.py`:

```python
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

* **How to verify:** Run `WORKER_ID=test-1 python broadcaster.py`. It should print the listening message and stay running without exiting. Press `Ctrl+C` when done testing.

---

## Step 4: Create the Pub/Sub Subscriber (`audit_logger.py`)

When a subscriber does **not** specify a `queue` group, it uses standard **Publish–Subscribe (Pub/Sub)**: it receives its own copy of matching messages. Using `*` in `orders.*` is a **wildcard** matching a single token after `orders.` (such as `orders.created` or `orders.updated`).

Create `audit_logger.py`:

```python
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

```

* **How to verify:** Run `python audit_logger.py`. It should print `[AUDIT] Subscribed to 'orders.*'...` and wait for events. Press `Ctrl+C` when done testing.

---

## Step 5: Create the Publisher (`order_service.py`)

The publisher connects to NATS and publishes JSON payloads to `orders.created`. Notice that `order_service.py` does not know or care how many subscribers are listening or what they do with the message.

Create `order_service.py`:

```python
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

```

* **How to verify:** With NATS running, run `python order_service.py`. It should print all 6 published orders and exit cleanly.

---

## Step 6: Run the Full Demo and Observe Behavior

Open **4 terminals** inside `nats-hands-on` with your virtual environment activated (`source venv/bin/activate`):

1. **Terminal 1:** `WORKER_ID=replica-1 python broadcaster.py`
2. **Terminal 2:** `WORKER_ID=replica-2 python broadcaster.py`
3. **Terminal 3:** `python audit_logger.py`
4. **Terminal 4:** `python order_service.py`

### What You Should See

* **Terminal 3 (`audit_logger.py`)** prints **all 6 orders** (Pub/Sub fan-out).
* **Terminals 1 & 2 (`broadcaster.py`)** split the 6 orders between them (for example, 3 on `replica-1` and 3 on `replica-2`) with **no duplicate order IDs** (Queue Group load balancing).

### Experiment: Core NATS Ephemeral Delivery

Stop Terminals 1, 2, and 3 (`Ctrl+C`), run `python order_service.py` in Terminal 4, and then restart `audit_logger.py` in Terminal 3. Those missed orders will **not** appear—by default, **Core NATS** uses *at-most-once* delivery and does not store messages when no subscriber is active. (Persistence and replay require **JetStream**.)

---

## Step 7: Clean Up

When you are finished experimenting, stop and remove the NATS container:

```bash
docker rm -f nats-demo

```

* **How to verify:** Run `docker ps -a --filter "name=nats-demo"`. The output should show no `nats-demo` container.

```

<ElicitationsGroup message="How would you like to continue with your README and project?">
  <Elicitation label="Add JetStream persistence to README" query="Update this README.md to add a step showing how to enable JetStream and persist messages when subscribers are offline."/>
  <Elicitation label="Add troubleshooting for connection errors" query="Add a Troubleshooting section to this README.md for common NATS connection and Docker port issues."/>
  <Elicitation label="Connect this to Exercise 4.6" query="Show how to adapt this project structure for a todo backend and broadcaster service running on Kubernetes."/>
</ElicitationsGroup>

```
