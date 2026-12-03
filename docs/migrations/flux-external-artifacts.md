# Flux sources: one GitRepository to one artifact per app

**Migrated:** 3 December 2026. Cleaned up on 3 December 2026.

All 120 app and infrastructure Kustomizations used the same source, the GitRepository `home-cluster`. Every commit gave that source a new revision, so every Kustomization reconciled, even when the commit only touched `docs/`.

Each app folder now has its own ExternalArtifact, which holds that folder and `k8s/components`. Flux's `source-watcher` controller builds the artifacts from the GitRepository, following two ArtifactGenerators in `k8s/flux/generators.yaml`. An artifact's revision comes from its content, so a commit to one app reconciles only that app.

## Decisions

- Each app got its own artifact. One artifact per tree (`apps` and `infrastructure`), as in [Flux's example](https://github.com/fluxcd/flux2-kustomize-helm-example/blob/main/clusters/production/artifacts.yaml), was rejected because editing one app would still reconcile its whole tree.
- The generators use `pathPattern`, so a new app folder gets its artifact automatically. A hand-written list would have needed an entry for each of the 76 folders.
- Every artifact includes `k8s/components`, because the Kustomizations refer to components by relative path.
- The artifacts keep the repo's paths, unlike Flux's example. No `spec.path` or `components` reference had to change.
- The `repos`, `apps` and `infrastructure` roots and the top-level `home-cluster` Kustomization stayed on the GitRepository. They deliver the generators and the Kustomizations themselves.
- The chart sources in `k8s/flux/repos` aren't in any artifact. HelmReleases refer to them as OCIRepository objects in the cluster, through `chartRef`.
- One app, `wallos`, went first as a pilot. No other app depends on it.

### Why two generators

A generator has one `pathPattern`, and every entry in `artifacts` is rendered for every folder it matches. Captures such as `{namespace}` match any folder name, and the pattern has no exclusions.

A single `@repo/k8s/{tree}/{namespace}/{app}` would also match nine folders under `k8s/components` and `k8s/flux`, such as `k8s/components/volsync/local`. An artifact whose target namespace doesn't exist makes the generator fail. Moving both trees under one parent would have avoided that, but changed every `path`.

## What changed

| | Before | After |
|---|---|---|
| Source of the 120 Kustomizations | GitRepository `home-cluster` | 76 ExternalArtifacts, 27 for `apps` and 49 for `infrastructure` |
| Editing one app | Everything reconciled | That app reconciles |
| Editing `docs/`, `talos/` or `terraform/` | Everything reconciled | None of the 120 reconcile |
| Editing `k8s/components` | Everything reconciled | All 120 reconcile |
| `dependsOn` in the same folder | Same revision and Ready | Same revision and Ready |
| `dependsOn` across folders | Same revision and Ready | Ready only |

The `dependsOn` change comes from kustomize-controller, which compares revisions only when both Kustomizations use the same source. In `infrastructure`, 28 dependencies are within a folder and 75 are across folders. In `apps`, three dependencies between apps became Ready-only: `kagent-agents` on `agentgateway-gateway`, `kmcp-gateway` on `agentgateway`, and `kmcp-mcps` on `kagent`. When one commit changes both sides, the dependent may apply first.

Each `ks.yaml` changed only its `sourceRef`. The artifact is named after the app folder and is in the Kustomization's own namespace:

```yaml
# before
sourceRef:
  kind: GitRepository
  name: home-cluster
  namespace: flux-system

# after
sourceRef:
  kind: ExternalArtifact
  name: wallos
```

`.agents/conventions/app/kustomization.md` has the new rule.

## What was done

The commands ran from the root of this repo, with `kubectl` on the cluster. `S` is a scratch directory. Before each push that switched Kustomizations, no VolSync job was active. Before the two large ones (steps 5 and 6), every Kustomization and HelmRelease was also Ready.

### 1. Enabled source-watcher

`source-watcher` was added to `components` in `k8s/infrastructure/flux-system/flux-operator/instance/values.yaml`:

```sh title="This repo"
F=k8s/infrastructure/flux-system/flux-operator/instance/values.yaml
sed -i 's/^    - source-controller$/&\n    - source-watcher/' $F
```

Building the FluxInstance before and after with `flux-operator build instance` showed the new controller (v2.3.1), the `ArtifactGenerator` CRD and `--feature-gates=ExternalArtifact=true` on kustomize-controller and helm-controller. Flux Operator adds that flag itself. helm-controller already had a `--feature-gates` flag, and its log showed all three gates loading.

No Helm release was busy or pending at the push, since both controllers restart. Everything was Ready about a minute after they did.

### 2. Added the generators

`k8s/flux/generators.yaml` has one generator per tree, identical apart from the tree's name:

```yaml
apiVersion: source.extensions.fluxcd.io/v1beta1
kind: ArtifactGenerator
metadata:
  name: apps
  namespace: flux-system
spec:
  sources:
    - alias: repo
      kind: GitRepository
      name: home-cluster
  pathPattern: "@repo/k8s/apps/{namespace}/{app}"
  artifacts:
    - name: "{app}"
      namespace: "{namespace}"
      originRevision: "@repo"
      copy:
        - from: "@repo/k8s/apps/{namespace}/{app}/**"
          to: "@artifact/k8s/apps/{namespace}/{app}/"
        - from: "@repo/k8s/components/**"
          to: "@artifact/k8s/components/"
```

Before the push, all 76 folder names were valid and unique, and their namespaces existed. The generators were Ready about 16 seconds after they appeared, with 27 and 49 artifacts, about 0.5 MB in total.

All 76 were then downloaded from `source-watcher` and compared with the repo. Every digest matched, every file was identical, and no artifact held another app's files.

!!! note
    The commit changed one file that no app uses, and 21 Kustomizations were briefly not Ready because of it. They were Ready again within 30 seconds.

### 3. Restarted source-watcher

`source-watcher` stores its artifacts in an `emptyDir`, so a new pod starts empty. To see how long the artifacts take to come back, its pod was deleted while nothing used them yet:

```sh title="Workstation"
OLD=$(kubectl get pod -n flux-system -o name | grep source-watcher)
kubectl delete -n flux-system $OLD --wait=false
```

All 76 were back within 7 seconds, with the same UID, digest, revision and URL, so a restart gives apps nothing new to apply. The storage stayed as it is, without a volume. The test didn't cover `source-controller` being down at the same time.

### 4. Switched wallos

Only `k8s/apps/default/wallos/ks.yaml` changed. `wallos` applied from its artifact about 40 seconds after the push. The other 75 artifacts kept their digests, the inventory had the same 7 objects, and the pod wasn't restarted.

### 5. Switched the rest of apps

This script replaced the `sourceRef` blocks:

```python title="switch.py"
import pathlib,sys
tree=sys.argv[1]
old='''  sourceRef:
    kind: GitRepository
    name: home-cluster
    namespace: flux-system
'''
n=0
for f in sorted(pathlib.Path('k8s',tree).glob('*/*/**/ks.yaml')):
    app=f.parts[3]; s=f.read_text(); c=s.count(old); n+=c
    if c: f.write_text(s.replace(old,f'  sourceRef:\n    kind: ExternalArtifact\n    name: {app}\n'))
print('replaced',n)
```

```sh title="This repo"
python3 $S/switch.py apps
```

It replaced 40 blocks in 26 files. With `wallos` that made 41 Kustomizations. Each one was built twice, from the full repo and from a copy holding only its artifact's files, and all 41 pairs were identical. Every artifact existed in its Kustomization's namespace.

After the push, all 41 applied from their artifacts and everything was Ready in about 50 seconds. The 46 running pods were the same and none had restarted, the 316 other objects compared kept their UIDs, and the 255 inventory entries were the same.

### 6. Switched infrastructure

`flux-system` was left out at first, so this variant of the script skipped it:

```python title="switch-infra.py"
import pathlib
old='''  sourceRef:
    kind: GitRepository
    name: home-cluster
    namespace: flux-system
'''
n=files=0
for f in sorted(pathlib.Path('k8s/infrastructure').glob('*/*/**/ks.yaml')):
    ns,app=f.parts[2],f.parts[3]
    if ns=='flux-system': continue
    s=f.read_text(); c=s.count(old)
    if c: n+=c; files+=1; f.write_text(s.replace(old,f'  sourceRef:\n    kind: ExternalArtifact\n    name: {app}\n'))
print('replaced',n,'in',files)
```

```sh title="This repo"
python3 $S/switch-infra.py
```

It replaced 75 blocks in 48 files. After the decision to move `flux-system` too, a third script did its four blocks in two files and removed the exception from the conventions:

````python title="switch-fs.py"
import pathlib
git='''  sourceRef:
    kind: GitRepository
    name: home-cluster
    namespace: flux-system
'''
n=0
for f in sorted(pathlib.Path('k8s/infrastructure/flux-system').glob('*/ks.yaml')):
    s=f.read_text(); n+=s.count(git)
    f.write_text(s.replace(git,f'  sourceRef:\n    kind: ExternalArtifact\n    name: {f.parts[3]}\n'))
print('replaced',n)
p='.agents/conventions/app/kustomization.md';s=open(p).read()
o='''The `flux-system` apps are the exception. They use the whole repo, so Flux can update and repair itself without `source-watcher`:

```yaml
sourceRef:
  kind: GitRepository
  name: home-cluster
  namespace: flux-system
```

'''
assert s.count(o)==1; open(p,'w').write(s.replace(o,''))
````

```sh title="This repo"
python3 $S/switch-fs.py
```

`flux-operator` and `flux-instance` share the `flux-operator` artifact, and `flux-monitoring` and `flux-webhook` share `addons`. The commented-out `tuppr-upgrades` block was switched as well and stayed commented out. All 79 builds matched the full-repo builds.

!!! note
    Two of those builds failed at first, `longhorn-storageclasses` and `prometheus-operator-crds`. Their folders have no `kustomization.yaml`, because Flux generates one. Built with a generated file, they matched. Those two comparisons left out `components`.

All 120 Kustomizations were on artifacts and everything was Ready about 50 seconds after the push. All 49 `infrastructure` artifacts changed, and the 27 in `apps` kept their digests. The 801 inventory entries were the same, and no Helm release got a new revision. 238 of 239 pods and 950 of 951 other objects were unchanged. The two that differed were a GitHub Actions runner's pod and PVC.

### 7. Updated the alerts and metrics

`k8s/components/alerts/alertmanager/_alert.yaml` didn't cover ArtifactGenerator or ExternalArtifact, so a stuck generator wouldn't have alerted. Both were added, and all 18 Alerts got the update. No real failure was sent through to Alertmanager. If `source-watcher` is down it sends no events, so these entries don't catch that. kube-prometheus-stack's `KubeDeploymentReplicasMismatch` rule covers every namespace, so it should, after 15 minutes.

## Rollback

Never needed or tested. The GitRepository is still there, so the switch can be undone by reverting commits in reverse order. The generators go only after every Kustomization is back on Git and Ready, because deleting them deletes the artifacts:

1. Revert `2c4d79a64`, `99c32b75f` and `447240d1e`, and push. The roots are on Git, so the Kustomizations get their old `sourceRef` back without `source-watcher`.

2. Once everything is Ready, revert `21220692e`, then `2bc4a5d2f`.

The alerts would then list two kinds that no longer exist, so the ArtifactGenerator and ExternalArtifact entries from `76a35037d` should go too.

If a change to the Flux values breaks `source-watcher` itself, the repair path is Helmfile, from a checkout with the fix:

```sh title="This repo"
helmfile -f bootstrap/helmfile.yaml -l name=flux-instance apply
```

This wasn't tested either. The `flux-instance` HelmRelease may need to be suspended first, or helm-controller may put the old values back.

!!! warning
    Keep the `-l` selector. Without it, Helmfile also processes Cilium and Longhorn, with `force: true`.

## Cleanup

The migration left nothing of its own to remove, since the roots still use the GitRepository. On 3 December 2026, `4b5c0bc7e` removed source kinds that were already unused: the HelmRepository, HelmChart and Bucket metrics and RBAC from kube-state-metrics, and HelmRepository from the alerts. The cluster has no objects of those kinds.

!!! note
    A `kube-state-metrics` restart was expected and didn't happen. The old config logged "forbidden" for Bucket for about 50 seconds, from 11:11:07, until the pod reloaded the new config by itself at 11:11:57.

## Follow-ups

- kube-state-metrics has no metrics for ArtifactGenerator and ExternalArtifact.
