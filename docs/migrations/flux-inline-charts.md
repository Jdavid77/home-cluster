# Helm chart sources: one shared folder to inline in each HelmRelease

**Migrated:** 3 December 2026. Cleaned up on 3 December 2026.

All 98 HelmReleases took their chart from 55 OCIRepository objects in `flux-system`, through `chartRef`. The sources were in `k8s/flux/repos/oci`, applied by a Kustomization named `repos` that `apps` and `infrastructure` depended on.

Each HelmRelease now declares its chart under `spec.chart`, and helm-controller generates one OCIRepository for it. `k8s/flux/repos` and the `repos` Kustomization are gone. Cosign checks were then added to 11 more charts. No Helm release was upgraded.

## Decisions

- The chart is declared inline, using the [chart reference](https://fluxcd.io/flux/components/helm/helmreleases/#chart-reference) of the HelmRelease. An earlier plan had a `repository.yaml` next to each HelmRelease, and its 47 files were discarded before they were committed.
- A chart's version and its values now change in the same object.
- `app-template` is inline too, in all 42 releases that use it. A namespace component with one shared `app-template` source was built first, then rejected in favor of having the chart inline in every release.
- The existing `verify` blocks, intervals, URLs and tags were copied unchanged. `layerSelector` was dropped, because the generated source defaults to the same values.
- The seven charts that the cluster depends on most (`cilium`, `longhorn`, `flux-operator`, `flux-instance`, `external-secrets`, `cert-manager` and `envoy-gateway`) went last, in their own commit.
- The old sources stayed until every release was inline and checked.
- The new `verify` blocks match the exact repository that signs the chart. The ones that already existed match a whole organization, such as `bjw-s-labs`, and were left alone.

## What changed

| | Before | After |
|---|---|---|
| Chart reference | `chartRef` | `chart` with `kind: OCIRepository` |
| Sources | 55 files, all in `flux-system` | 98 generated, named `<namespace>-<release>`, in the HelmRelease's namespace |
| Registry polls | 55 sources | 98 sources |
| Releases with a verified chart | 52 | 63 |
| `app-template` version bump | One file | About 40 files |
| `apps` and `infrastructure` | `dependsOn: repos` | No dependency |

Each release now depends on its own source, which has to be Ready before that release can upgrade.

```yaml
# before
chartRef:
  kind: OCIRepository
  name: app-template
  namespace: flux-system

# after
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
```

Two ResourceSets hold six of the releases: `actions-runner-system/actions-runner-controller/runners` and `backup/postgres/cron`, both under `k8s/infrastructure`. Renovate doesn't read the string in `resourcesTemplate`, so their `tag:` has a `# renovate: datasource=docker depName=...` comment above it.

The rules for new apps are in `.agents/conventions/app/helm-release.md`.

## What was done

One-off scripts did the edits and checks. They aren't kept here, only what they did. No VolSync job was active before the pushes.

### 1. Recorded a baseline

Before the first change, the revision, chart version and last deploy time of all 98 releases were saved, along with every pod's start time. A script compared the cluster with them after each push.

Once each push had settled, all 98 releases were unchanged and everything was Ready. The only new pods were a GitHub Actions runner, a Trivy scan and a scheduled `epub2md` job.

### 2. Tried separate source files

`b9bc4dac0` added an `app-template` component at `k8s/components/repos/app-template` and included it in 10 namespaces. `f147cbb80` then moved two releases: `shelfmark` to its namespace's component, and `reflector` to a `repository.yaml` next to its HelmRelease. Both kept their revision and pods.

The other 47 `repository.yaml` files were ready but uncommitted when the inline form turned up, and were dropped.

### 3. Piloted the inline form

A script replaced the `chartRef` in each HelmRelease with the spec of the source it named. The pilot was `shelfmark`, which has a signed chart, and `reflector`, which doesn't.

Before the push, the whole repo was converted in a scratch copy. A second script compared each new `chart` with the old source, and checked that nothing else in the HelmRelease had changed. It found 92 releases identical and none bad. The other six are in the two ResourceSets, which were checked separately with `flux-operator build resourceset`.

!!! note
    A plain `kubectl apply --dry-run=server` was rejected, because `chart` and `chartRef` can't both be set and a plain apply leaves the old field in place. Flux owns `chartRef` on all 98 releases (kustomize-controller on 92, flux-operator on 6), so its server-side apply removes it. The dry runs were repeated as a server-side apply under the owner's name, and passed.

After the push (`57e06c3c3`), `shelfmark` stayed on revision 69 and `reflector` on 30, and no pod restarted. The generated source `media-shelfmark` had `SourceVerified=True`, and Flux pruned the `repository.yaml` source of `reflector`.

!!! note
    Flux's documentation warns that switching from `chart` to `chartRef` makes Helm upgrade the release. The opposite switch, done here, caused no upgrade.

### 4. Converted the rest

The same script changed 85 files: 83 HelmReleases and the two ResourceSets. All 83 matched their old sources, and the server-side dry runs passed.

After the push (`8dc2466d5`), everything settled in about two minutes. 91 of the 98 releases were inline, and the 49 with a `verify` block were all verified.

### 5. Converted the critical charts

The seven were converted the same way and matched their old sources. After the push (`520531a24`), none had a new revision:

| Release | Chart | Revision |
|---|---|---|
| `cilium` | 1.20.5 | 57 |
| `longhorn` | 1.13.0 | 202 |
| `flux-operator` | 0.64.0 | 26 |
| `flux-instance` | 0.64.0 | 31 |
| `external-secrets` | 2.15.0 | 15 |
| `cert-manager` | v1.21.3 | 9 |
| `envoy-gateway` | 1.10.0 | 15 |

### 6. Fixed the lint

The lint's value-order check found the `app-template` files by `name: app-template`, which the inline form doesn't have. It had skipped the converted files and passed without checking them. `e39c6181a` made it match `/helm/app-template` instead, which finds the same 38 files as before. A deliberately misordered copy of `shelfmark` failed as it should, and no real file was out of order.

### 7. Removed the old sources

`97d57f71b` removed the old files, along with both `dependsOn: repos` and the 10 namespace includes of the component:

```sh title="This repo"
git rm -r k8s/flux/repos k8s/flux/repos.yaml k8s/components/repos
```

Afterwards the `repos` Kustomization was gone and the cluster had 98 chart sources, one per release, with 52 verified.

### 8. Verified more charts

46 releases had no `verify` block. A script looked for a signature on each chart at its running version, and who made it. Eleven had keyless signatures made in GitHub Actions. Each got a `verify` block:

| Commit | Charts | Signed by |
|---|---|---|
| `9adc72a4b` | `metrics-server` | `home-operations/charts-mirror` |
| | `x509-certificate-exporter` | `enix/x509-certificate-exporter` |
| `7723c70de` | `keda`, `keda-add-ons-http` | `home-operations/charts-mirror` |
| | `konflate` | `home-operations/konflate` |
| | `tuppr` | `home-operations/tuppr` |
| | `victoria-logs` | `VictoriaMetrics/helm-charts` |
| | `external-secrets` | `external-secrets/external-secrets` |
| | `cilium` | `cilium/cilium` |
| `9f90df1b5` | `reloader` | `stakater/Reloader` |
| `2fcfa27b5` | `renovate-operator` | `mogenius/renovate-operator` |

All 63 verified releases passed. Flux also accepted signatures whose index entry has the artifact type `application/vnd.oci.empty.v1+json` (`reloader` and `renovate-operator`).

Of the 35 releases without a check, 34 have charts with no signature at the running version. Kyverno was last seen signed at 3.5.3 and runs 3.10.0, and Spegel signed some old releases. The last one, `cert-manager`, is signed with a fixed key and SHA-512. The published key verifies the signature and its digest matches the chart, but the block was skipped, and whether Flux can check a SHA-512 signature wasn't tested.

## Rollback

Never needed, and not tested on the cluster. The reverts below apply without conflicts in a clone at `568a4f460`. The releases need the old sources back before they can use `chartRef` again:

1. Revert `568a4f460` (the conventions), then the four cosign commits from step 8, newest first, then `97d57f71b`. Push, and wait for the old sources to be Ready.

2. Revert `520531a24`, `8dc2466d5` and `57e06c3c3`, in that order.

3. Revert `e39c6181a`, so the lint finds the `app-template` files again.

!!! warning
    Going back to `chartRef` makes Helm upgrade every release, according to Flux's documentation.

To drop one cosign check only, remove its `verify` block.

## Cleanup

Done on 3 December 2026, in step 7. Nothing from the old layout is left in the cluster.

## Follow-ups

- Check Renovate's next run. It should find the inline charts and both ResourceSets, and put every `app-template` file in one PR. If it doesn't group them, it needs a group rule.
- The `chart_ref_name` label in `k8s/infrastructure/monitoring/kube-prometheus-stack/app/config.yaml` is now always empty.
