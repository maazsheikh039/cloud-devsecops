# Layered Security Architecture & Control Assurance

Reference implementation of a three-zone architecture (edge, app, data) with `pytm` threat modeling, a two-tier PKI (`openssl` root CA + `step-ca` issuing CA), `nftables` host segmentation, Keycloak RBAC/brute-force controls, ModSecurity/OWASP CRS WAF, `trivy` IaC/SBOM checks, `lynis`/OpenSCAP verification, and an automated control traceability matrix.
