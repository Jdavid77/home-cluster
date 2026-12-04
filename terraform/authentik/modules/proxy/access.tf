resource "authentik_group" "this" {
  for_each = toset(local.access_groups)

  name = each.value
}

resource "authentik_policy_binding" "this" {
  for_each = authentik_group.this

  target = authentik_application.this.uuid
  group  = each.value.id
  order  = index(sort(local.access_groups), each.key)
}
