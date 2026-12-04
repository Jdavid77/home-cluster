# App Directory Structure

Every app lives at `k8s/{tree}/{namespace}/{app}/`, where `{tree}` is `apps` or `infrastructure` (see `../repo/structure.md`), and follows a two-level layout.

## Layout

```
k8s/{tree}/{namespace}/{app}/
├── ks.yaml          # Flux Kustomization — see kustomization.md
└── app/
    ├── kustomization.yaml   # lists all files in this directory
    ├── helm-release.yaml    # HelmRelease
    └── secret.yaml          # ExternalSecret (opt-in)
```

## Choosing the namespace

The namespace is the user's decision. Don't pick one: list the namespace folders under `k8s/apps/` and `k8s/infrastructure/`, and ask the user which one the app belongs in, or whether it needs a new one. Nothing goes in `default`.

A new namespace folder needs a `namespace.yaml` and a `kustomization.yaml` that sets `namespace:` and lists `./namespace.yaml` and the apps' `ks.yaml` files. Copy the components from a sibling namespace in the same tree.

## `app/kustomization.yaml`

Schema comment rules are defined in `schema-comments.md`.

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
  - helm-release.yaml
  - secret.yaml          # only if the app has secrets
```
