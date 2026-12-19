# Bookstore API Kubernetes Lab

Three-node `k3d` (`k3s` v1.35) lab covering a non-root Python Bookstore API container image (1.0/2.0), ResourceQuota/LimitRange, ConfigMaps/Secrets, RBAC, hardened Deployments, init + sidecar logging Pod, Job/CronJob, Traefik Ingress, default-deny NetworkPolicies, rolling updates/rollbacks/canary, Kustomize staging overlay, Helm release lifecycle, and workload/API troubleshooting.
