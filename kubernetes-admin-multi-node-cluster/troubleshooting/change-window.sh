#!/usr/bin/env bash
set -euo pipefail
docker exec cka-control-plane sh -c "cp /etc/kubernetes/manifests/kube-scheduler.yaml /root/kube-scheduler.yaml.orig && sed -i 's#--kubeconfig=/etc/kubernetes/scheduler.conf#--kubeconfig=/etc/kubernetes/scheduler.cnf#' /etc/kubernetes/manifests/kube-scheduler.yaml"
kubectl -n kube-system scale deployment coredns --replicas=0 >/dev/null
kubectl -n tracker patch service api -p '{"spec": {"selector": {"app": "api-v2"}}}' >/dev/null
docker exec cka-worker2 sh -c "sed -i 's#clientCAFile: /etc/kubernetes/pki/ca.crt#clientCAFile: /etc/kubernetes/pki/ca-bundle.crt#' /var/lib/kubelet/config.yaml && systemctl restart kubelet"
echo "Change window completed."
