# GitOps with Kubernetes & ArgoCD

A hands-on implementation guide and reference setup for declarative Kubernetes deployments using **GitOps**, **ArgoCD**, **Kustomize**, and **GitHub Actions**.
<img width="1344" height="756" alt="image" src="https://github.com/user-attachments/assets/aa2606a8-3422-4d65-978d-e8cf5dbad213" />

---

## Overview

Traditional CI/CD pipelines rely on a **push-based** deployment model where the CI runner requires direct credentials and network access to the Kubernetes cluster to run `kubectl apply`.

**GitOps** reverses this into a **pull-based** model:
- **Git is the Single Source of Truth** for both application code and declarative infrastructure manifests.
- **CI (GitHub Actions)** builds, tests, and pushes container images, then updates the image tag in Git.
- **CD (ArgoCD)** runs inside the Kubernetes cluster, continuously monitors the Git repository, and automatically reconciles cluster state whenever changes are detected.

---

## Architecture & Workflow
```
Developer ──(git push)──▶ GitHub Repo (App Code + K8s Manifests)
         │
         ▼
GitHub Actions (CI)
   1. Build & push Docker image
   2. Run kustomize edit set image
   3. Commit updated kustomization.yaml
        │
        ▼
ArgoCD Controller (CD)
Polls repo & syncs desired state
       │
       ▼
Kubernetes Cluster
```

---
#### Quick Start
##### 1. Install ArgoCD in the Cluster
```
kubectl create namespace argocd
kubectl apply -n argocd -f [https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml](https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml)
## Repository Structure

Using **Kustomize** `base` and `overlays` avoids duplicating manifests across environments:

```text
.
├── .github/
│   └── workflows/
│       └── build-publish.yaml     # CI pipeline to build image & update manifests
├── argocd/
│   ├── staging-app.yaml           # Declarative ArgoCD Application (Staging)
│   └── prod-app.yaml              # Declarative ArgoCD Application (Production)
├── base/
│   ├── deployment.yaml            # Common Deployment definition
│   ├── service.yaml               # Common Service definition
│   └── kustomization.yaml         # Base Kustomize config
└── overlays/
    ├── staging/
    │   └── kustomization.yaml     # Staging image tags & namePrefix
    └── prod/
        ├── deployment.yaml        # Production replica/resource patches
        └── kustomization.yaml     # Production patches & release tags

```
---

### Quick Start
###### 1. Install ArgoCD in the Cluster
```
kubectl create namespace argocd
kubectl apply -n argocd -f [https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml](https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml)
```
- Expose the ArgoCD API server (using LoadBalancer or port-forwarding):

```Bash
# Option A: LoadBalancer
kubectl patch svc argocd-server -n argocd -p '{"spec": {"type": "LoadBalancer"}}'

# Option B: Local port-forward
kubectl port-forward svc/argocd-server -n argocd 8080:443
```
- Retrieve the initial admin password:
```bash
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```
##### 2. Configure Kustomize Overlays
base/kustomization.yaml

```YAML
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - deployment.yaml
  - service.yaml
```
`overlays/prod/kustomization.yaml`
```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - ../../base
namePrefix: prod-
patches:
  - path: deployment.yaml
images:
  - name: PROJECT/IMAGE
    newName: your-username/your-app
    newTag: latest
```
##### 3. Deploy Declaratively via ArgoCD Application CRD
Define the ArgoCD Application resource (argocd/prod-app.yaml) with automated sync, pruning, and self-healing enabled:
```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: myapp-production
  namespace: argocd
spec:
  project: default
  source:
    repoURL: [https://github.com/your-username/your-repo.git](https://github.com/your-username/your-repo.git)
    path: overlays/prod
    targetRevision: HEAD
  destination:
    server: [https://kubernetes.default.svc](https://kubernetes.default.svc)
    namespace: production
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```
- Apply the application manifest:

```
kubectl apply -n argocd -f argocd/prod-app.yaml
```
##### 4. Automate Image Updates with GitHub Actions
Create .github/workflows/build-publish.yaml so every push builds a tagged image and updates kustomization.yaml:

```yaml
name: Build and Publish

on:
  push:
    branches: [main]

permissions:
  contents: write

jobs:
  build-publish:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Log in to Docker Hub
        uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}

      - name: Build and push Docker image
        run: |
          docker build --tag "${{ secrets.DOCKERHUB_USERNAME }}/your-app:${{ github.sha }}" .
          docker push "${{ secrets.DOCKERHUB_USERNAME }}/your-app:${{ github.sha }}"

      - name: Set up Kustomize
        uses: imranismail/setup-kustomize@v3

      - name: Update Kustomize image tag
        working-directory: overlays/staging
        run: |
          kustomize edit set image PROJECT/IMAGE=${{ secrets.DOCKERHUB_USERNAME }}/your-app:${{ github.sha }}

      - name: Commit updated manifest
        uses: EndBug/add-and-commit@v9
        with:
          add: overlays/staging/kustomization.yaml
          message: "chore(release): deploy ${{ github.sha }}"
```
##### Key GitOps Benefits
- Security: External CI runners never hold cluster credentials (kubeconfig or service account tokens).

- Auditability: Every cluster change maps to a Git commit with full git log history.

- Instant Rollbacks: Revert broken deployments cleanly using git revert <commit-sha>.

- Drift Prevention: With selfHeal: true, manual kubectl edit changes in the cluster are automatically overwritten to match Git.
```
<ElicitationsGroup message="Want to tailor this README to your exact setup?">
  <Elicitation label="Adapt README for separate code and config repositories" query="Update this GitOps README for a two-repository architecture where application source code and Kubernetes/ArgoCD configuration live in separate Git repositories."/>
  <Elicitation label="Add staging on main and production on Git tags workflow" query="Update the GitHub Actions and ArgoCD sections in the README so commits to main deploy to staging and Git tags deploy to production."/>
  <Elicitation label="Generate a downloadable README.md file" query="Export this GitOps README as a downloadable README.md file."/>
</ElicitationsGroup>
```

