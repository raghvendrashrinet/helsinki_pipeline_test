### Two Types of Admission Webhooks

1. `Mutating Admission Webhook`: Can modify the incoming object before it is saved.
	- Example (Istio): When you create a Pod in a namespace with istio-injection=enabled, kube-apiserver sends the Pod YAML to Istio's mutating webhook (istiod), which edits the YAML to inject the istio-proxy sidecar container and sends it back.
2. `Validating Admission Webhook`: Can only accept or reject the object (it cannot change it).
	- Example (Policy Enforcement): Tools like OPA Gatekeeper or Kyverno use validating webhooks to block pods that lack required labels, run as root, or pull images from untrusted registries.  
**Mutating webhook creates the new yaml as per rquired and then passes to api-server**
```mermaid
flowchart TD
    Client["User / kubectl / Controller"] -- "1. API Request (Create / Update / Delete)" --> API

    subgraph API["kube-apiserver"]
        direction TB
        HTTP["HTTP Handler"] --> Auth["AuthN & AuthZ"]
        Auth --> Mutating["Mutating Admission<br/>(Built-in + MutatingWebhook)"]

        Mutating -- "2. AdmissionReview<br/>(HTTP POST)" --> ExtMutating["External Mutating Webhook<br/>(Injects defaults / sidecars)"]
        ExtMutating -- "3. Modified<br/>Object" --> Mutating

        Mutating --> Schema["Object Schema Validation"]
        Schema --> Validating["Validating Admission<br/>(Built-in + ValidatingWebhook)"]

        Validating -- "4. AdmissionReview<br/>(HTTP POST)" --> ExtValidating["External Validating Webhook<br/>(Enforces custom policies)"]
        ExtValidating -- "5. Allow /<br/>Deny" --> Validating

        Validating -- "(If Allowed)" --> Etcd["Persist to etcd"]
    end
```
---

### When you label a namespace with istio-injection=enabled
**Istio pod injection step**

1. The Init Container (istio-init)
What it is: A short-lived container that runs before your nginx or istio-proxy containers start,

`What it does`: It uses iptables (or eBPF/CNI) to rewrite the pod's network routing rules. Specifically, it redirects all incoming traffic (except SSH/special ports) to Envoy's inbound port (15006) and all outgoing traffic to Envoy's outbound port (15001). This ensures your nginx app never talks directly to the network—everything passes through the sidecar proxy without changing a single line of app code.

2. The Two Running Containers
`nginx (Your Application Container any,App container)`: Runs your actual workload completely unaware that a service mesh is wrapped around it.

`istio-proxy (The Envoy Sidecar)`: Runs a lightweight pilot-agent process alongside the Envoy proxy.

`pilot-agent bootstraps the proxy`, talks to istiod over xDS APIs to fetch live routing rules, and manages TLS certificate rotation.

3. The Injected Volumes & Mounts
Every mount shown in your terminal output serves a specific control-plane or security purpose for `istio-proxy:`

workload-certs (/var/run/secrets/workload-spiffe-credentials) & istio-token (/var/run/secrets/tokens):

istio-token is a short-lived Kubernetes ServiceAccount JWT token that pilot-agent uses 
istiod-ca-cert (/var/run/secrets/istio) & istio-ca-crl (/var/run/secrets/istio/crl):

Holds the root Certificate Authority (CA) certificate and Certificate Revocation List (CRL) so Envoy can verify that certificates presented by other pods in the mesh are valid and unrevoked.

istio-envoy (/etc/istio/proxy) & istio-data (/var/lib/istio/data):

Stores Envoy's dynamically generated bootstrap configuration (envoy-rev.json), runtime state, and local Unix domain sockets used for internal communication between pilot-agent and Envoy.

istio-podinfo (/etc/istio/pod):

Exposes Kubernetes Downward API metadata (pod labels, annotations, namespace, and pod IP) as files so Envoy can attach accurate service labels to telemetry metrics and access logs.

kube-api-access-... (/var/run/secrets/kubernetes.io/serviceaccount):

Standard Kubernetes projected volume providing the default service account token and cluster CA bundle (present on almost all Kubernetes pods, not unique to Istio).

4. Other Injected Pod Metadata & Resources
`Annotations (sidecar.istio.io/status, prometheus.io/scrape, etc.`): Records the exact version and checksum of the injected sidecar configuration and tells monitoring scrapers where to pull Envoy metrics (port 15090).

Resource Requests & Limits (memory: 40Mi request / 1Gi limit, cpu: "2" limit): Sets guardrails on the istio-proxy container so a spike in network traffic doesn't trigger an Out-Of-Memory (OOM) kill on your node.

Envoy handles the actual data plane traffic: enforcing mTLS encryption, retries, timeouts, circuit breaking, and emitting Prometheus metrics and distributed traces.
