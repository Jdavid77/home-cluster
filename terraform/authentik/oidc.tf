locals {
  oidcs = [
    {
      authentik_oidc_application_name        = "Grafana"
      authentik_oidc_application_icon_url    = "https://w1.pngwing.com/pngs/950/813/png-transparent-github-logo-grafana-influxdb-dashboard-visualization-web-application-installation-data-plugin-thumbnail.png"
      authentik_oidc_application_description = "Grafana OAuth application"
      authentik_oidc_client_type             = "confidential"
      authentik_oidc_sub_mode                = "hashed_user_id"
      authentik_oidc_redirect_uris           = [{ url = "https://grafana.${local.external_host}/login/generic_oauth" }]
      authentik_oidc_access_groups           = ["grafana-admins", "grafana-viewers"]
    },
    {
      authentik_oidc_application_name        = "Linkding"
      authentik_oidc_application_icon_url    = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons/png/linkding.png"
      authentik_oidc_application_description = "Linkding OAuth application"
      authentik_oidc_client_type             = "confidential"
      authentik_oidc_sub_mode                = "hashed_user_id"
      authentik_oidc_redirect_uris           = [{ url = "https://bookmarks.${local.external_host}/oidc/callback/" }]
      authentik_oidc_grant_types             = ["authorization_code", "refresh_token"]
    },
    {
      authentik_oidc_application_name        = "agentgateway-MCP"
      authentik_oidc_application_icon_url    = "https://pbs.twimg.com/profile_images/2060173161937661955/h5E0qB8i.jpg"
      authentik_oidc_application_description = "AgentGateway MCP OAuth application"
      authentik_oidc_client_type             = "public"
      authentik_oidc_sub_mode                = "user_username"
      # Public client: only local MCP clients may receive authorization codes
      authentik_oidc_redirect_uris  = [{ matching_mode = "regex", url = "http://(localhost|127\\.0\\.0\\.1):[0-9]+/callback" }]
      authentik_oidc_grant_types    = ["authorization_code", "refresh_token"]
      authentik_oidc_offline_access = true
    },
  ]

}

module "oidc" {

  for_each = { for oidc in local.oidcs : oidc.authentik_oidc_application_name => oidc }

  source = "./modules/oidc"

  providers = {
    authentik = authentik
  }

  authentik_oidc_application_name        = each.value.authentik_oidc_application_name
  authentik_oidc_application_icon_url    = each.value.authentik_oidc_application_icon_url
  authentik_oidc_application_description = each.value.authentik_oidc_application_description
  authentik_oidc_redirect_uris           = each.value.authentik_oidc_redirect_uris
  authentik_oidc_client_type             = each.value.authentik_oidc_client_type
  authentik_oidc_sub_mode                = each.value.authentik_oidc_sub_mode
  authentik_oidc_grant_types             = lookup(each.value, "authentik_oidc_grant_types", null)
  authentik_oidc_offline_access          = lookup(each.value, "authentik_oidc_offline_access", false)
  authentik_oidc_access_groups           = lookup(each.value, "authentik_oidc_access_groups", null)
}
