#!/usr/bin/env bash
set -euo pipefail
unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy || true

sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg jq unzip git openssl

sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.asc --yes
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl enable --now docker
sudo usermod -aG docker "$USER"

curl -fsSLo /tmp/trivy.tgz https://github.com/aquasecurity/trivy/releases/download/v0.69.3/trivy_0.69.3_Linux-64bit.tar.gz
tar -xzf /tmp/trivy.tgz -C /tmp trivy
sudo install -m 0755 /tmp/trivy /usr/local/bin/trivy
curl -fsSLo /tmp/kubectl https://dl.k8s.io/release/v1.35.8/bin/linux/amd64/kubectl
sudo install -m 0755 /tmp/kubectl /usr/local/bin/kubectl
curl -fsSLo /tmp/k3d https://github.com/k3d-io/k3d/releases/download/v5.9.0/k3d-linux-amd64
sudo install -m 0755 /tmp/k3d /usr/local/bin/k3d

mkdir -p ~/seclab/{iac/insecure,iac/fixed,k8s/insecure,k8s/app,k8s/rbac,k8s/tests,app,app-insecure,minio,bao,ir,minio-data}
cd ~/seclab

cat <<ENV > ~/seclab/.env
export MINIO_ROOT_USER=seclabadmin
export MINIO_ROOT_PASSWORD=$(openssl rand -hex 16)
export MINIO_KMS_KEY=$(head -c 32 /dev/urandom | base64)
export ANALYST_PW=$(openssl rand -hex 12)
export APPWRITER_PW=$(openssl rand -hex 12)
export BAO_ROOT_TOKEN=root
ENV
chmod 600 ~/seclab/.env

cat <<'HELP' > ~/seclab/helpers.sh
# shellcheck shell=bash
source "$HOME/seclab/.env"
export LAB="$HOME/seclab"
export BAO_URL="http://127.0.0.1:8200"
bao() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="${BAO_ROOT_TOKEN:-root}" openbao bao "$@"
}
export -f bao
HELP
source ~/seclab/helpers.sh

mkdir -p /tmp/minio-build
cat <<'DF' > /tmp/minio-build/Dockerfile
FROM golang:1.24-bookworm AS build
ENV CGO_ENABLED=0 GOBIN=/out
RUN go install github.com/minio/minio@RELEASE.2025-04-22T22-12-26Z
RUN go install github.com/minio/mc@RELEASE.2025-04-16T18-13-26Z
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl && rm -rf /var/lib/apt/lists/*
COPY --from=build /out/minio /usr/local/bin/minio
COPY --from=build /out/mc /usr/local/bin/mc
ENTRYPOINT ["/usr/local/bin/minio"]
DF
sg docker -c 'docker build -t seclab-minio:2025-04-22 /tmp/minio-build && docker create --name mc-src seclab-minio:2025-04-22 >/dev/null && docker cp mc-src:/usr/local/bin/mc /tmp/mc && docker rm mc-src >/dev/null'
sudo install -m 0755 /tmp/mc /usr/local/bin/mc

# Task 1: IaC & K8s manifests (fixed, properly indented)
cat <<'TF' > ~/seclab/iac/fixed/main.tf
terraform {
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 5.0" }
  }
}
provider "aws" {
  region = "eu-west-1"
}
resource "aws_kms_key" "reports" {
  description             = "CMK for finance reports"
  deletion_window_in_days = 30
  enable_key_rotation     = true
}
resource "aws_s3_bucket" "reports" {
  bucket = "cloudco-finance-reports"
}
resource "aws_s3_bucket_public_access_block" "reports" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.reports.arn
    }
  }
}
resource "aws_s3_bucket_versioning" "reports" {
  bucket = aws_s3_bucket.reports.id
  versioning_configuration {
    status = "Enabled"
  }
}
resource "aws_security_group" "web" {
  name        = "web-sg"
  description = "Web tier"
  vpc_id      = "vpc-12345678"
  ingress {
    description = "SSH from the internal VPC range only"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
  egress {
    description = "HTTPS to internal services only"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }
}
resource "aws_iam_policy" "app" {
  name = "shop-app-policy"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "ListReportsBucket"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = "arn:aws:s3:::cloudco-finance-reports"
      },
      {
        Sid      = "ReadReports"
        Effect   = "Allow"
        Action   = ["s3:GetObject"]
        Resource = "arn:aws:s3:::cloudco-finance-reports/*"
      }
    ]
  })
}
TF

cat <<'YAML' > ~/seclab/k8s/app/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: shop
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/audit: restricted
YAML

cat <<'YAML' > ~/seclab/k8s/app/deployment.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: shop-api
  namespace: shop
automountServiceAccountToken: false
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-api
  namespace: shop
  labels:
    app: shop-api
spec:
  replicas: 1
  selector:
    matchLabels:
      app: shop-api
  template:
    metadata:
      labels:
        app: shop-api
    spec:
      serviceAccountName: shop-api
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        runAsUser: 10001
        runAsGroup: 10001
        fsGroup: 10001
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: api
          image: shop-api:1.0
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 8080
          env:
            - name: DB_PASSWORD_FILE
              value: /run/secrets/db/password
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities:
              drop: ["ALL"]
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 250m
              memory: 128Mi
          volumeMounts:
            - name: tmp
              mountPath: /tmp
            - name: db-secret
              mountPath: /run/secrets/db
              readOnly: true
      volumes:
        - name: tmp
          emptyDir: {}
        - name: db-secret
          secret:
            secretName: shop-db
YAML

cat <<'YAML' > ~/seclab/k8s/app/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: shop-api
  namespace: shop
spec:
  selector:
    app: shop-api
  ports:
    - name: http
      port: 8080
      targetPort: 8080
YAML

# Task 2: MinIO SSE + IAM policies
sg docker -c 'docker rm -f minio >/dev/null 2>&1 || true; source "$HOME/seclab/.env"; docker run -d --name minio -p 127.0.0.1:9000:9000 -p 127.0.0.1:9001:9001 -e MINIO_ROOT_USER="$MINIO_ROOT_USER" -e MINIO_ROOT_PASSWORD="$MINIO_ROOT_PASSWORD" -e MINIO_KMS_SECRET_KEY="seclab-key:${MINIO_KMS_KEY}" -v "$HOME/seclab/minio-data:/data" seclab-minio:2025-04-22 server /data --console-address ":9001"'
curl -fsS --retry 20 --retry-delay 2 --retry-all-errors -o /dev/null http://127.0.0.1:9000/minio/health/live
mc alias set local http://127.0.0.1:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"
mc mb local/finance-reports local/app-logs --ignore-existing
mc encrypt set sse-s3 local/finance-reports
printf 'quarter,revenue\nQ1,CONFIDENTIAL-Q1-REVENUE-1250000\n' > /tmp/q1-report.csv
mc cp /tmp/q1-report.csv local/finance-reports/q1-report.csv

cat <<'JSON' > ~/seclab/minio/finance-readonly.json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ListFinanceBucket",
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetBucketLocation"],
      "Resource": "arn:aws:s3:::finance-reports"
    },
    {
      "Sid": "ReadFinanceObjects",
      "Effect": "Allow",
      "Action": ["s3:GetObject"],
      "Resource": "arn:aws:s3:::finance-reports/*"
    }
  ]
}
JSON

cat <<'JSON' > ~/seclab/minio/app-writer.json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "WriteOnlyAppLogs",
      "Effect": "Allow",
      "Action": ["s3:PutObject"],
      "Resource": ["arn:aws:s3:::app-logs/*"]
    },
    {
      "Sid": "DenyDeleteEverywhere",
      "Effect": "Deny",
      "Action": ["s3:DeleteObject"],
      "Resource": ["arn:aws:s3:::*"]
    }
  ]
}
JSON

mc admin user add local analyst "$ANALYST_PW" || true
mc admin policy create local finance-readonly ~/seclab/minio/finance-readonly.json || true
mc admin policy attach local finance-readonly --user analyst
mc admin user add local app-writer "$APPWRITER_PW" || true
mc admin policy create local app-writer ~/seclab/minio/app-writer.json || true
mc admin policy attach local app-writer --user app-writer

# Task 3: OpenBao KV, AppRole, Transit & rotation
sg docker -c 'docker rm -f openbao >/dev/null 2>&1 || true; docker run -d --name openbao --cap-add=IPC_LOCK -p 127.0.0.1:8200:8200 -e BAO_DEV_ROOT_TOKEN_ID=root -e BAO_DEV_LISTEN_ADDRESS=0.0.0.0:8200 openbao/openbao:2.1.0 server -dev -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200'
curl -fsS --retry 20 --retry-delay 2 --retry-all-errors -o /dev/null "$BAO_URL/v1/sys/health"
bao audit enable file file_path=/tmp/bao-audit.log hmac_accessor=false 2>/dev/null || true
DBPASS=$(openssl rand -hex 16)
bao kv put secret/shop/db username=shop_app password="$DBPASS"
bao kv put secret/finance/bank iban=GB00CLOUD00000000000000
bao secrets enable transit 2>/dev/null || true
bao write -f transit/keys/shop-key 2>/dev/null || true

cat <<'HCL' > ~/seclab/bao/shop-app.hcl
path "secret/data/shop/*" {
  capabilities = ["read"]
}
path "transit/encrypt/shop-key" {
  capabilities = ["update"]
}
path "transit/decrypt/shop-key" {
  capabilities = ["update"]
}
HCL
bao policy write shop-app - < ~/seclab/bao/shop-app.hcl
bao auth enable approle 2>/dev/null || true
bao write auth/approle/role/shop-app token_policies=shop-app token_ttl=15m token_max_ttl=30m secret_id_ttl=4h secret_id_num_uses=5
ROLE_ID=$(bao read -field=role_id auth/approle/role/shop-app/role-id)
echo "$ROLE_ID" > "$LAB/bao/role_id"; chmod 600 "$LAB/bao/role_id"
bao write -f transit/keys/shop-key/rotate >/dev/null
bao write transit/keys/shop-key/config min_decryption_version=2 >/dev/null

# Task 4: Hardened shop-api:1.0 image
cat <<'PY' > ~/seclab/app/app.py
import os
from flask import Flask, jsonify

app = Flask(__name__)

def secret_loaded() -> bool:
    path = os.environ.get("DB_PASSWORD_FILE", "/run/secrets/db/password")
    try:
        with open(path, encoding="utf-8") as fh:
            return len(fh.read().strip()) > 0
    except OSError:
        return False

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/")
def index():
    return jsonify(service="shop-api", version="1.0", db_secret_loaded=secret_loaded(), uid=os.getuid())
PY

cat <<'REQ' > ~/seclab/app/requirements.txt
flask==3.1.0
werkzeug==3.1.3
gunicorn==23.0.0
REQ

cat <<'DF' > ~/seclab/app/Dockerfile
FROM python:3.12-alpine3.20
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN apk upgrade --no-cache \
    && addgroup -g 10001 app \
    && adduser -u 10001 -G app -S -D app
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt
COPY app.py .
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s CMD wget -q -O- http://127.0.0.1:8080/health || exit 1
CMD ["gunicorn", "--bind", "0.0.0.0:8080", "--workers", "1", "--worker-tmp-dir", "/tmp", "app:app"]
DF
sg docker -c 'docker build --pull -t shop-api:1.0 ~/seclab/app'
