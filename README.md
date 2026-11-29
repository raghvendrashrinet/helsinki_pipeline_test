# CI/CD deployment with Kustomize

## Workflow overview

The GitHub Actions deployment workflow runs on pushes to `main`, `develop`, and `staging`. It has two jobs:

```text
Push to main, develop, or staging
                 |
                 v
      +----------------------+
      | CI: ci-build         |
      | - Form image tags    |
      | - Build backend and  |
      |   frontend images    |
      | - Push both images   |
      +----------+-----------+
                 |
       job outputs via needs
                 |
                 v
      +----------------------+
      | CD: cd-deploy        |
      | - Receive image tags |
      | - Log in to Azure    |
      | - Select AKS context |
      | - Render/apply with  |
      |   Kustomize          |
      | - Check rollouts     |
      +----------------------+
```

The `Run Unit Tests` step currently only prints a message; it does not run tests.

## CI: build and publish images

The CI job builds from `./Backend` and `./Frontend`, then pushes both images to the Docker Hub `projects` repository. The commit SHA makes each image tag unique:

```text
<REGISTRY_NAME>/projects:todo-backend-<commit-sha>
<REGISTRY_NAME>/projects:todo-frontend-<commit-sha>
```

Configure the GitHub Actions variable `REGISTRY_NAME` with your Docker Hub username or organization, and the secret `REGISTRY_PASSWORD` with its password or access token.

### Passing image tags from CI to CD

Each GitHub Actions job runs separately. `GITHUB_ENV` makes `BACKEND_TAG` and `FRONTEND_TAG` available to later steps in `ci-build`, such as the Docker build and push step. It does not pass them to `cd-deploy`.

The workflow also writes the tags to `GITHUB_OUTPUT`. The `image-tags` step exposes them as step outputs; `ci-build.outputs` exposes those as job outputs. The `needs` and `env` settings in `cd-deploy` then make the values available there:

```text
Form Image Tags step
  |-- GITHUB_ENV ------> later steps in ci-build
  |
  +-- GITHUB_OUTPUT --> step outputs
                           |
                           v
                    ci-build.outputs
                           |
                           v
                 needs.ci-build.outputs
                           |
                           v
                 env in cd-deploy
```

This is why the tags are written to both files: `GITHUB_ENV` serves later steps in the same job; `GITHUB_OUTPUT` carries the values through declared job outputs to the dependent job.

## CD: deploy to AKS

The deploy job depends on `ci-build`, so it starts after the images have been pushed. It checks out the repository, logs in to Azure using the `AZURE_CREDENTIALS` secret, sets the AKS context, updates the namespace and image references, applies the rendered resources, and waits for both application deployments to roll out.

The workflow currently uses resource group `rg1` and cluster `myAKSCluster`; update these values to match your AKS cluster. Configure `AZURE_CREDENTIALS` as the Azure service principal credentials JSON expected by `azure/login`.

The namespace logic uses `project` for `main`. For other branches, it replaces `/` with `-` in the branch name (for example, `feature/demo` becomes `feature-demo`), then creates and targets that namespace.

## Delete an environment when a branch is deleted

The separate `.github/workflows/delete-environment.yaml` workflow listens for GitHub's `delete` event. It ignores deleted tags and protects `main` and the shared `project` namespace; for any other deleted branch it applies the same `/`-to-`-` namespace naming rule and deletes that namespace from AKS:

```text
Delete branch "feature/demo"
          |
          v
Namespace name: "feature-demo"
          |
          v
Azure login -> select AKS -> kubectl delete namespace
```

Deleting a namespace removes the Kubernetes resources inside it, so this is destructive cleanup. The workflow reuses `AZURE_CREDENTIALS`, resource group `rg1`, and AKS cluster `myAKSCluster`; keep those settings consistent with the deploy workflow. GitHub only runs this workflow for branch deletion if the workflow file is present on the repository's default branch.

## How Kustomize handles images

The backend and frontend manifests use the literal image placeholders `BACKEND_IMAGE` and `FRONTEND_IMAGE` (without `$`). These names must match the `name` values under `images` in `kustomization.yaml`.

In each `images` entry:

- `name` is the placeholder found in a deployment manifest.
- `newName` is the Docker image repository.
- `newTag` is a default tag.

The checked-in defaults (`todo-backend2.10` and `todo-frontend2.8`) are used if the workflow does not override them. During deployment, `kustomize edit set image` replaces those defaults with the commit-specific values passed from CI:

```bash
kustomize edit set image \
  BACKEND_IMAGE="$BACKEND_TAG" \
  FRONTEND_IMAGE="$FRONTEND_TAG"
```

Using separate placeholders lets both applications share the `projects` repository while retaining different tags.

## How Kustomize handles namespaces and applies resources

`kubectl create namespace "$NAMESPACE"` creates the namespace in the cluster. `kustomize edit set namespace "$NAMESPACE"` updates the namespace setting in the checked-out `kustomization.yaml`; it does not create a Kubernetes namespace. `kustomize build .` renders the configured resources, and `kubectl apply -f -` sends that output to the cluster:

```bash
kubectl create namespace "$NAMESPACE" || true
kustomize edit set namespace "$NAMESPACE"
kustomize edit set image \
  BACKEND_IMAGE="$BACKEND_TAG" \
  FRONTEND_IMAGE="$FRONTEND_TAG"
kustomize build . | kubectl apply -f -
```

These `kustomize edit` changes affect only the workflow's checkout. The current Kustomize resources also include `manifests/00-namespace.yaml`, which declares a fixed `project` namespace. Kustomize does not rename a Namespace resource when changing the namespace setting, so branch deployments will also apply that fixed Namespace resource unless it is removed from the resources list.