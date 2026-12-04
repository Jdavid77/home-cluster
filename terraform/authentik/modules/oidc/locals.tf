locals {
  application_name_normalized = replace(trimspace(var.authentik_oidc_application_name), " ", "-")
  access_groups               = coalesce(var.authentik_oidc_access_groups, ["${lower(local.application_name_normalized)}-users"])
}
