
# NATS Messaging Knowledge Base

A consolidated reference covering **NATS** messaging fundamentals, delivery guarantees, multi-service architecture, Kubernetes/Prometheus monitoring, and scaling patterns.
<img width="1344" height="756" alt="image" src="https://github.com/user-attachments/assets/74066817-4b0a-450e-adff-a63740217ce8" />

---

## 1. What is a Messaging System & Why NATS?

A **messaging system** (or message broker / message queue) lets distributed services communicate asynchronously through an intermediary rather than calling each other's HTTP APIs directly. Services do not need to know each other's network addresses or be online at the exact same moment, which decouples components and makes scaling independent services much easier.

**NATS** is a lightweight, high-performance, open-source messaging system used to decouple microservices and scale workloads cleanly.

---

## 2. Core NATS Concepts

* **Subjects:** Messages in NATS are addressed using named **subjects**—typically one subject per purpose (such as `mapper_status`, `mapper_data`, `saver_data`, and `processed_data`, or `orders.created`). Publishers send messages with a subject; subscribers listen to subjects.
* **Publish–Subscribe (Pub/Sub):** In the default Pub/Sub model, **all** active subscribers listening to a matching subject receive a copy of the published message.
* **Queue Mode (Queue Groups):** When subscribers join a queue group on a subject, NATS delivers each published message to **only one** subscriber in that group—enabling load balancing across multiple replicas without duplicate processing.
* **Delivery Semantics (Core NATS vs. JetStream):**
  * **Core NATS** provides *at-most-once* delivery: if no subscriber is listening or active when a message is sent, the message is not received/retained.
  * **JetStream** adds persistence and supports *at-least-once* or *exactly-once* delivery semantics.
* **Acknowledgements & Crash Recovery:** Downstream services can publish an acknowledgement subject (such as `processed_data`) after completing work so upstream components can track progress and recover even if a service crashes.

---

## 3. Visual Flow Diagram

The diagram below illustrates how a publisher, NATS subjects, a **Queue Group** (load-balanced worker replicas), and a **Pub/Sub** subscriber interact:

<img width="1344" height="756" alt="image" src="https://github.com/user-attachments/assets/ad7031c2-d3bd-4baa-9eb2-45f3da0c2f64" />


* **Publisher (`order_service.py`)** publishes events to a subject (`orders.created`) without coupling to downstream consumers.
* **Queue Group Workers (`broadcaster.py`)** share a queue group (`broadcaster-workers`), so each message is delivered to only one worker replica.
* **Pub/Sub Subscriber (`audit_logger.py`)** subscribes independently (for example with a wildcard like `orders.*`) and receives a copy of every matching message.
# NATS Messaging Knowledge Base

A consolidated reference covering **NATS** messaging fundamentals, delivery guarantees, multi-service architecture, Kubernetes/Prometheus monitoring, and scaling patterns.

---

## 1. What is a Messaging System & Why NATS?

A **messaging system** (or message broker / message queue) lets distributed services communicate asynchronously through an intermediary rather than calling each other's HTTP APIs directly. Services do not need to know each other's network addresses or be online at the exact same moment, which decouples components and makes scaling independent services much easier.

**NATS** is a lightweight, high-performance, open-source messaging system used to decouple microservices and scale workloads cleanly.

---

## 2. Core NATS Concepts

* **Subjects:** Messages in NATS are addressed using named **subjects**—typically one subject per purpose (such as `mapper_status`, `mapper_data`, `saver_data`, and `processed_data`, or `orders.created`). Publishers send messages with a subject; subscribers listen to subjects.
* **Publish–Subscribe (Pub/Sub):** In the default Pub/Sub model, **all** active subscribers listening to a matching subject receive a copy of the published message.
* **Queue Mode (Queue Groups):** When subscribers join a queue group on a subject, NATS delivers each published message to **only one** subscriber in that group—enabling load balancing across multiple replicas without duplicate processing.
* **Delivery Semantics (Core NATS vs. JetStream):**
  * **Core NATS** provides *at-most-once* delivery: if no subscriber is listening or active when a message is sent, the message is not received/retained.
  * **JetStream** adds persistence and supports *at-least-once* or *exactly-once* delivery semantics.
* **Acknowledgements & Crash Recovery:** Downstream services can publish an acknowledgement subject (such as `processed_data`) after completing work so upstream components can track progress and recover even if a service crashes.

---

## 3. Visual Flow Diagrams

### Pub/Sub vs. Queue Group Flow

![NATS Hands-On Project Message Flow Architecture](watermarked_img_8289160481130735586.png)

* **Publisher (`order_service.py`)** publishes events to a subject (`orders.created`) without coupling to downstream consumers.
* **Queue Group Workers (`broadcaster.py`)** share a queue group (`broadcaster-workers`), so each message is delivered to only one worker replica.
* **Pub/Sub Subscriber (`audit_logger.py`)** subscribes independently (for example with a wildcard like `orders.*`) and receives a copy of every matching message.

### Fetcher, Mapper, and Saver Pipeline (Subjects & Queue Modes)

```mermaid
flowchart LR
    subgraph NATS["NATS Messaging Bus"]
        S_STATUS["Subject: mapper_status<br/>(Pub/Sub)"]
        S_MDATA["Subject: mapper_data<br/>(Queue Mode)"]
        S_SDATA["Subject: saver_data<br/>(Queue Mode)"]
        S_ACK["Subject: processed_data<br/>(Pub/Sub)"]
    end

    Fetcher["Fetcher<br/>(Unscaled, tracks 100-item chunks)"]
    Mapper1["Mapper Replica 1<br/>(Queue Group)"]
    Mapper2["Mapper Replica N<br/>(Queue Group)"]
    Saver1["Saver Replica 1<br/>(Queue Group)"]
    Saver2["Saver Replica M<br/>(Queue Group)"]

    Mapper1 -->|"1. Ready status"| S_STATUS
    Mapper2 -->|"1. Ready status"| S_STATUS
    S_STATUS -->|"2. Notify ready"| Fetcher

    Fetcher -->|"3. Publish chunk (100 items)"| S_MDATA
    S_MDATA -->|"4. Delivered to ONE Mapper"| Mapper1
    S_MDATA -.->|"4. Delivered to ONE Mapper"| Mapper2

    Mapper1 -->|"5. Publish processed chunk"| S_SDATA
    Mapper2 -.->|"5. Publish processed chunk"| S_SDATA
    S_SDATA -->|"6. Delivered to ONE Saver"| Saver1
    S_SDATA -.->|"6. Delivered to ONE Saver"| Saver2

    Saver1 -->|"7. Publish save ACK"| S_ACK
    Saver2 -.->|"7. Publish save ACK"| S_ACK
    S_ACK -->|"8. Mark chunk completed"| Fetcher
```
---

## 4. Reference Architecture: Fetcher, Mapper, and Saver

To process a large dataset (such as `100,000` JSON objects) that would take hours sequentially, heavy work can be split into independently scalable services communicating over NATS subjects:

1. **Fetcher (unscaled):** Splits data into chunks (e.g., `100` objects per chunk), tracks unprocessed/saved chunks, subscribes to `mapper_status` for availability and `processed_data` for save acknowledgements, and publishes chunks to `mapper_data`.
2. **Mapper (scalable via queue mode):** Announces readiness on `mapper_status`, subscribes to `mapper_data` in **queue mode** so each chunk goes to only one Mapper, processes the chunk, and publishes results to `saver_data`.
3. **Saver (scalable via queue mode):** Subscribes to `saver_data` in **queue mode** so each processed chunk is handled by one Saver, saves the data, and publishes an acknowledgement to `processed_data`.

---

## 5. Kubernetes Deployment & Prometheus/Grafana Monitoring

### Installing NATS via Helm
Add the NATS Helm repository and install NATS in the `nats` namespace with the Prometheus exporter enabled:

```bash
helm repo add nats [https://nats-io.github.io/k8s/helm/charts/](https://nats-io.github.io/k8s/helm/charts/)
helm repo update
helm upgrade --install my-nats nats/nats \
  --namespace nats \
  --create-namespace \
  --set promExporter.enabled=true
```

#### Scraping NATS Metrics with Prometheus
Configure Prometheus (nats-prom-values.yaml) to scrape the NATS exporter /metrics endpoint on port 7777:
```yaml
alertmanager:
  enabled: false
pushgateway:
  enabled: false
server:
  remoteWrite: []
extraScrapeConfigs: |
  - job_name: nats
    metrics_path: /metrics
    static_configs:
      - targets:
          - my-nats-0.my-nats-headless.nats.svc.cluster.local:7777
```
Apply Prometheus and Grafana via Helm, then port-forward Grafana (kubectl port-forward -n monitoring svc/grafana 3000:80) to view dashboards using key PromQL queries:

- Target up/down: up{job="nats"}

- Connection count: sum(nats_varz_connections)

- Message throughput in/out: rate(nats_varz_in_msgs[5m]), rate(nats_varz_out_msgs[5m])

- Byte throughput in/out: rate(nats_varz_in_bytes[5m]), rate(nats_varz_out_bytes[5m])


#### 6. Exercise 4.6 Pattern: Scaling a Broadcaster Service
When building a broadcaster service that forwards todo status updates from NATS to an external chat/webhook target (such as Discord, Telegram, Slack, or a generic HTTP webhook):

1. `Backend publishes` on saving or updating todos to a NATS subject.

2. `Broadcaster subscribes` using a queue group so scaling to 6 replicas does not send duplicate notifications to the external service.

3. `Trade-off acceptance`: Under Core NATS, if all services are healthy, a randomly missing message is acceptable whereas duplicate external notifications are avoided by queue-group delivery.
