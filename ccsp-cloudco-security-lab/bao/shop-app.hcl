path "secret/data/shop/*" {
  capabilities = ["read"]
}
path "transit/encrypt/shop-key" {
  capabilities = ["update"]
}
path "transit/decrypt/shop-key" {
  capabilities = ["update"]
}
