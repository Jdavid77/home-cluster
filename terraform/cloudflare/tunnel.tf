# Tunnel for k8s/infrastructure/network/cloudflared; its ingress rules stay in that app's config.yaml (config_src = local)
resource "random_bytes" "tunnel_secret" {
  length = 32
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "home" {
  account_id    = local.account_id
  name          = "home-cluster"
  config_src    = "local"
  tunnel_secret = random_bytes.tunnel_secret.base64
}

# external-dns points every route on the external gateway at the apex, so the apex is what enters the tunnel
resource "cloudflare_dns_record" "apex" {
  zone_id = local.zone_id
  name    = "jnobrega.com"
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.home.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
}
