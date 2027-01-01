# Network Policy Conventions

Egress rules are driven by pod labels under `egress.jnobrega.com/`. Each label has one policy, so a pod's labels show exactly what it may reach:

- **Shared destinations**, which any pod may need, are `CiliumClusterwideNetworkPolicy` objects in `k8s/infrastructure/kube-system/cilium/netpol/`.
- **App-specific destinations** are namespaced `CiliumNetworkPolicy` objects next to the pods that use them, so they only apply in that namespace.

## Labels

| Label | Effect | Policy |
|---|---|---|
| `egress.jnobrega.com/default: deny` | The pod starts with no egress at all | `deny-default.yaml` |
| `egress.jnobrega.com/<destination>: allow` | The pod may reach `<destination>` | `allow-<destination>.yaml` |
| `egress.jnobrega.com/nas: allow` | Exempts the pod from `deny-nas`, which blocks every pod from the NAS | `deny-nas.yaml`, `allow-nas.yaml` |

Only two values are used: `deny` for the default and `allow` for destinations.

An `allow-*` label only matters on pods that also have `default: deny`. Pods without it keep open egress, so the label changes nothing for them. `nas` is the exception: every pod is blocked from the NAS unless it has `nas: allow`.

## Destinations

Shared, in `k8s/infrastructure/kube-system/cilium/netpol/`:

| Destination | Opens |
|---|---|
| `dns` | kube-dns, port 53 UDP/TCP |
| `internet` | `0.0.0.0/0` on 443, except `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` |
| `kube-apiserver` | The Kubernetes API |
| `nas` | The OMV NAS, `192.168.1.84` |

App-specific:

| Destination | Opens | For | Policy folder |
|---|---|---|---|
| `konflate` | konflate (`development`), port 8080 | GitHub Actions runners | `k8s/infrastructure/actions-runner-system/actions-runner-controller/runners/` |
| `flux-receiver` | notification-controller (`flux-system`), port 9292 behind the `webhook-receiver` Service | GitHub Actions runners | same |
| `kromgo` | kromgo (`monitoring`), port 8080 | GitHub Actions runners | same |

A locked-down pod almost always needs `dns` as well as its destinations.

## Adding a destination

1. Create `allow-<destination>.yaml` and list it in its folder's `kustomization.yaml`:
    - **Shared destination:** a `CiliumClusterwideNetworkPolicy` in `k8s/infrastructure/kube-system/cilium/netpol/`, as below.
    - **App-specific destination:** the same, but `kind: CiliumNetworkPolicy` (schema `ciliumnetworkpolicy_v2.json`), in the folder of the pods that use it. Don't put a cluster-wide policy in a Flux Kustomization with `targetNamespace`: kustomize would add a namespace to it.

    ```yaml
    # yaml-language-server: $schema=https://k8s-schemas-jnobrega.pages.dev/cilium.io/ciliumclusterwidenetworkpolicy_v2.json
    # Allows <what, and why>.
    apiVersion: cilium.io/v2
    kind: CiliumClusterwideNetworkPolicy
    metadata:
      name: allow-<destination>
    spec:
      endpointSelector:
        matchLabels:
          egress.jnobrega.com/<destination>: allow
      # Only adds to what the pod may reach; never puts it into default-deny itself
      enableDefaultDeny:
        egress: false
        ingress: false
      egress:
        - toEndpoints:
            - matchLabels:
                k8s:io.kubernetes.pod.namespace: <namespace>
                app.kubernetes.io/name: <app>
          toPorts:
            - ports:
                - port: "<pod port>"
                  protocol: TCP
    ```

2. Add `egress.jnobrega.com/<destination>: allow` to the pods that need it.
3. Add the destination to the right table above.

Rules:

- Always set `enableDefaultDeny` to `false` on `allow-*` policies. Without it, selecting a pod would put that pod into default-deny.
- Use the pod port, not the Service port: Cilium checks traffic after the Service has forwarded it.
- Match pods on their selector labels, with the namespace label `k8s:io.kubernetes.pod.namespace`.

## Where the labels go

Put the labels on the **pod**, not on the Deployment:

| Source | Field |
|---|---|
| app-template | `defaultPodOptions.labels`, or `controllers.<name>.pod.labels` for one controller |
| Other charts | The chart's pod label value, usually `podLabels` |
| Plain manifests | `spec.template.metadata.labels` |
| Charts without a pod label value | A Flux `postRenderers` patch on the Deployment |

GitHub Actions runners get theirs from the `egress` list of each input in `k8s/infrastructure/actions-runner-system/actions-runner-controller/runners/resourceset.yaml`. The template always adds `default: deny`, because runners run workflow and PR code.
