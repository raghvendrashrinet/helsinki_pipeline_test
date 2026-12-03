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
