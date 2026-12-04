# HelmRelease Conventions

All apps use the `app-template` chart. Every HelmRelease declares its chart inline under `spec.chart`, and Flux generates the OCIRepository from it.

## Skeleton

```yaml
# yaml-language-server: $schema=https://k8s-schemas-jnobrega.pages.dev/helm.toolkit.fluxcd.io/helmrelease_v2.json
apiVersion: helm.toolkit.fluxcd.io/v2
kind: HelmRelease
metadata:
  name: &app my-app
spec:
  interval: 15m
  timeout: 5m
  chart:
    kind: OCIRepository
    spec:
      interval: 5m
      url: oci://ghcr.io/bjw-s-labs/helm/app-template
      ref:
        tag: 5.3.0
      verify:
        provider: cosign
        matchOIDCIdentity:
          - issuer: "^https://token.actions.githubusercontent.com$"
            subject: "^https://github.com/bjw-s-labs/.*$"
  maxHistory: 2
  values:
    controllers:
      my-app:
        annotations:
          reloader.stakater.com/auto: "true"
        containers:
          app:
            image:
              repository: ghcr.io/example/my-app
              tag: 1.0.0@sha256:<digest>
            resources:
              requests:
                cpu: 10m
                memory: 128Mi

    service:
      app:
        controller: *app
        ports:
          http:
            port: &port 8080

    # route — see routing.md for the full route block
```

## Chart source

- Never use `chartRef` or write an OCIRepository for a chart.
- `app-template`: copy the `chart` block, with its current tag, from an existing release. Every release uses the same one.
- Other charts: use an OCI registry and pin `ref.tag`.
- Add `verify` when the chart has a keyless cosign signature, and leave it out otherwise: it blocks an unsigned chart.
- Match `subject` to the repo whose workflow signs the chart. For a new `verify` block, prefer the exact repo (`^https://github.com/cilium/cilium/.*$`) over the whole org. The signing repo isn't always the one in the chart URL, so read it from the signing certificate.
- After pushing, the generated source `<namespace>-<release>` must show `SourceVerified=True`.

In a ResourceSet's `resourcesTemplate`, Renovate can't see the chart, so annotate the tag:

```yaml
ref:
  # renovate: datasource=docker depName=ghcr.io/bjw-s-labs/helm/app-template
  tag: 5.3.0
```

## Ordering

Canonical key order is defined in `ordering.yaml` (keys `hr_values`, `hr_controller`, `hr_container`) and enforced by the lint check.

**Top-level `values:` keys** (optional keys omitted when not needed):

```
defaultPodOptions → controllers → service → route → persistence → serviceAccount → rbac
```

**Inside `controllers.<name>:`**

```
replicas → strategy → annotations → initContainers → containers → pod
```

**Inside `containers.<name>:`**

```
image → env → envFrom → probes → securityContext → resources
```

## Rules

- `metadata.name` always uses `&app` anchor; reference with `*app` in `service.app.controller`, `healthChecks`, and `backendRefs`.
- A blank line above and below each multi-line top-level key of `values:` (`controllers`, `service`, `route`, `persistence`, …), and none inside them. Consecutive one-line keys (`installCRDs: true`) stay together with no blank line between them. A comment above a key stays attached to it, so the blank line goes above the comment.
- `maxHistory: 2` always.
- `interval: 15m`, `timeout: 5m` always.
- Controller name matches the app name (same as `metadata.name`).
- Always add `reloader.stakater.com/auto: "true"` annotation on the controller.
- Image tag must include the digest pinned with `@sha256:<digest>`.
- Port defined as `&port <number>` anchor; referenced with `*port` in `backendRefs`.

## Probes

Add liveness/readiness probes when the app exposes a health endpoint. Use an anchor to avoid duplication:

```yaml
probes:
  liveness: &probes
    enabled: true
    custom: true
    spec:
      httpGet:
        path: /health
        port: *port
      initialDelaySeconds: 0
      periodSeconds: 10
      timeoutSeconds: 1
      failureThreshold: 3
  readiness: *probes
  startup:
    enabled: false
```

## Postgres init container

When the app needs postgres, add an `init-db` initContainer and an `envFrom` anchor shared with the main container:

```yaml
initContainers:
  init-db:
    image:
      repository: ghcr.io/home-operations/postgres-init
      tag: 18.4@sha256:<digest>
    envFrom: &envFrom
      - secretRef:
          name: my-app-secret
containers:
  app:
    envFrom: *envFrom
```
