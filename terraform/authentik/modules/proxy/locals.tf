locals {
  application_name_normalized = replace(trimspace(var.authentik_proxy_application_name), " ", "-")
  access_groups               = coalesce(var.authentik_proxy_access_groups, ["${lower(local.application_name_normalized)}-users"])
}
