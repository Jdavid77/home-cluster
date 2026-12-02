# Model Conventions

How to add a hosted chat model for the kagent agents. Agents call the `llm` gateway with a Substrate actor JWT, and agentgateway checks it and adds the provider key.

Not covered here:

- Hosted models for other clients: see `k8s/apps/automation/agentgateway/models/openrouter-rerank.yaml`.
- Models hosted in the cluster: see `k8s/apps/automation/llmkube/models/qwen3-embedding-0-6b.yaml`.

## Before you add it

| Requirement | Why |
|---|---|
| Supports tool calling and streaming over OpenAI chat completions | Agents work through tools and stream replies |
| Pinned model ID, no `latest` alias | The model must not change without a commit |
| No `:batch` variant | Too slow for agents that answer alerts |
| Context window fits the agent's longest run | Every tool result stays in the context |
| Acceptable data retention and training policy | Agents send logs and cluster details |
| Running out of quota can't break a critical agent | Free tiers and monthly balances suit light agents, not alert triage |

## Naming

One name, `{provider}-{model}`, for both files, the `AgentgatewayBackend`, the `HTTPRoute`, the `ModelConfig` and any model-specific policy.

- `{provider}` is who serves and bills the model, not who made it: `openrouter`, `cloudflare`.
- `{model}` is the family without a version: `claude-haiku`, not `claude-haiku-5-5`. If two versions run side by side, the second one gets the version in its name.
- The base path is `/{provider}/{model}`.

## Files to touch

Paths are relative to `k8s/apps/automation/`.

| File | Change |
|---|---|
| `agentgateway/models/{provider}-{model}.yaml` | New: backend and route |
| `agentgateway/models/policy.yaml` | Add the route to the `targetRefs` of `llm-agent-auth` |
| `agentgateway/models/kustomization.yaml` | Add the file |
| `agentgateway/models/secret.yaml` | New provider only: add its ExternalSecret |
| `kagent/models/{provider}-{model}.yaml` | New: `ModelConfig` |
| `kagent/models/kustomization.yaml` | Add the file |

A route missing from `targetRefs` still works, but without the JWT check, so anything that reaches the gateway can use the provider key. `/lint` fails on it.

## Backend and route

```yaml
# yaml-language-server: $schema=https://k8s-schemas-jnobrega.pages.dev/agentgateway.dev/agentgatewaybackend_v1alpha1.json
apiVersion: agentgateway.dev/v1alpha1
kind: AgentgatewayBackend
metadata:
  name: {provider}-{model}
spec:
  ai:
    provider:
      openai:
        model: {pinned model ID}
      host: {provider host}
      port: 443
      path: {provider chat completions path}
  policies:
    auth:
      secretRef:
        name: agentgateway-{provider}
    tls:
      sni: {provider host}
---
# yaml-language-server: $schema=https://k8s-schemas-jnobrega.pages.dev/gateway.networking.k8s.io/httproute_v1.json
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: {provider}-{model}
spec:
  parentRefs:
    - name: llm
      sectionName: http
  rules:
    - matches:
        - path:
            type: Exact
            value: /{provider}/{model}/chat/completions
      backendRefs:
        - group: agentgateway.dev
          kind: AgentgatewayBackend
          name: {provider}-{model}
```

A workaround for a provider goes in the same file, as an `AgentgatewayPolicy` with a comment saying why. See `cloudflare-gpt-oss.yaml`.

## ModelConfig

```yaml
# yaml-language-server: $schema=https://k8s-schemas-jnobrega.pages.dev/api.kagent.dev/modelconfig_v1alpha3.json
apiVersion: api.kagent.dev/v1alpha3
kind: ModelConfig
metadata:
  name: {provider}-{model}
spec:
  provider: OpenAI
  # Only a label: the backend sets the model
  model: {model}
  stream: true
  openAI:
    apiFormat: chatCompletions
    baseUrl: http://llm.automation.svc.cluster.local/{provider}/{model}
  actorJwt:
    audiences:
      - llm-gateway
    expirationSeconds: 900
```

Every agent names its model in `spec.modelConfig.name`. None use `default-model-config`.

## Provider keys

- One ExternalSecret per provider, named `agentgateway-{provider}`, with the key in an `Authorization` entry. This is an exception to the naming in `../app/external-secrets.md`.
- New providers use `/agentgateway/{provider}` in Akeyless. `/kagent/openrouter` and `/kagent/cloudflare` predate this and stay.
- Give the key the narrowest permission the provider offers, and a spend cap if there is one.
- Only the backend references the key, never a `ModelConfig`.

## Rollout

1. Commit the model with no agent using it, then check:
   - the `agentgateway-models` and `kagent-models` Kustomizations are Ready
   - the route is `Accepted` with `ResolvedRefs`
   - `llm-agent-auth` is `Attached` to all its targets
   - a request without a token gets a 401
2. Move `secrets-audit-agent` to it in a second commit and run it once:
   - it calls a tool and carries on after the result
   - the final reply isn't cut off
   - the gateway logs show the expected model and no 4xx or 5xx
3. Move the agent the model was added for, and put `secrets-audit-agent` back.

To roll back, revert the agent's `modelConfig.name`. Remove a model in its own commit, once no agent references it, by undoing every row in [Files to touch](#files-to-touch). Remove the provider's secret only with its last model.
