# Residual risk register (initial)

| ID | Flow / element | Threat | Decision | Justification / compensating control |
|---|---|---|---|---|
| R1 | WAF -> API (HTTP) | Sniffing / tampering inside app zone | Accept (temporary) | Segmented internal network; mTLS planned |
| R2 | API -> IdP JWKS (HTTP) | Key substitution | Accept (temporary) | Same zone; TLS/pinning planned |
