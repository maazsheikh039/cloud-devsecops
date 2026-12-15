terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "eu-west-1"
}

# CIS 1.8 / 1.9
resource "aws_iam_account_password_policy" "org" {
  minimum_password_length        = 8 # TODO (remediate): CIS 1.8 requires >= 14
  password_reuse_prevention      = 1 # TODO (remediate): CIS 1.9 - prevent reuse (use 24)
  require_lowercase_characters   = true
  require_uppercase_characters   = true
  require_numbers                = true
  require_symbols                = true
  allow_users_to_change_password = true
}

# CIS 1.16
resource "aws_iam_policy" "ops_admin" {
  name        = "ops-admin"
  description = "Operations team policy"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "*" # TODO (remediate): least privilege - list only the needed actions
      Resource = "*" # TODO (remediate): scope to specific ARNs
    }]
  })
}

# CIS 5.2
resource "aws_security_group" "bastion" {
  name        = "bastion-sg"
  description = "Bastion access"
  vpc_id      = "vpc-0123456789abcdef0"

  ingress {
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"] # TODO (remediate): restrict to the corporate range 10.20.0.0/16
  }

  egress {
    description = "All outbound"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# CIS 3.8
resource "aws_kms_key" "logs" {
  description         = "CloudTrail log encryption"
  enable_key_rotation = false # TODO (remediate)
}

resource "aws_s3_bucket" "trail" {
  bucket = "nimbuspay-cloudtrail-logs"
}

# CIS 2.1.5
resource "aws_s3_bucket_public_access_block" "trail" {
  bucket                  = aws_s3_bucket.trail.id
  block_public_acls       = false # TODO (remediate)
  block_public_policy     = false # TODO (remediate)
  ignore_public_acls      = false # TODO (remediate)
  restrict_public_buckets = false # TODO (remediate)
}

# CIS 3.1 / 3.2 / 3.7
resource "aws_cloudtrail" "main" {
  name                       = "nimbuspay-trail"
  s3_bucket_name             = aws_s3_bucket.trail.id
  is_multi_region_trail      = false # TODO (remediate)
  enable_log_file_validation = false # TODO (remediate)
  # TODO (remediate): add kms_key_id referencing aws_kms_key.logs.arn
}

# CIS 2.2.1
resource "aws_ebs_volume" "data" {
  availability_zone = "eu-west-1a"
  size              = 50
  encrypted         = false # TODO (remediate)
}
