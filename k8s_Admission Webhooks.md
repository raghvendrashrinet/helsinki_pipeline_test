### Two Types of Admission Webhooks

1. `Mutating Admission Webhook`: Can modify the incoming object before it is saved.
	- Example (Istio): When you create a Pod in a namespace with istio-injection=enabled, kube-apiserver sends the Pod YAML to Istio's mutating webhook (istiod), which edits the YAML to inject the istio-proxy sidecar container and sends it back.
2. `Validating Admission Webhook`: Can only accept or reject the object (it cannot change it).
	- Example (Policy Enforcement): Tools like OPA Gatekeeper or Kyverno use validating webhooks to block pods that lack required labels, run as root, or pull images from untrusted registries.
```mermaid
flowchart TD
    Req["Incoming Object"] --> Mutating["Mutating Admission Webhook"]
    Mutating -- "AdmissionReview" --> MutExt["External Mutating Webhook<br/>(e.g., istiod sidecar injection)"]
    MutExt -- "Modified Object" --> Mutating
    
    Mutating --> Validating["Validating Admission Webhook"]
    Validating -- "AdmissionReview" --> ValExt["External Validating Webhook<br/>(e.g., OPA Gatekeeper / Kyverno)"]
    ValExt -- "Allow / Reject" --> Validating
    
    Validating -- "Allowed" --> Saved["Saved Object"]
```
