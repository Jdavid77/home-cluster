# Values for /cloudflared/tunnel (TUNNEL_ID) and /cloudflared/credentials (AccountTag, TunnelSecret, TunnelID)
output "tunnel_id" {
  value = cloudflare_zero_trust_tunnel_cloudflared.home.id
}

output "tunnel_credentials" {
  value = {
    AccountTag   = local.account_id
    TunnelSecret = random_bytes.tunnel_secret.base64
    TunnelID     = cloudflare_zero_trust_tunnel_cloudflared.home.id
  }
  sensitive = true
}
