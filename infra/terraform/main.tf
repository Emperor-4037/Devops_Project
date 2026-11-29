terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

locals {
  aws_ami_id = var.aws_ami != "" ? var.aws_ami : data.aws_ami.ubuntu.id
}

resource "aws_security_group" "aiops" {
  name        = "aiops-sg-${var.aws_region}"
  description = "Agentic AIOps instances"

  dynamic "ingress" {
    for_each = [22, 80, 5666, 8000]
    content {
      from_port   = ingress.value
      to_port     = ingress.value
      protocol    = "tcp"
      cidr_blocks = [var.allowed_cidr]
    }
  }

  # Let the two instances reach each other over their private IPs.
  dynamic "ingress" {
    for_each = [22, 80, 5666, 8000]
    content {
      from_port = ingress.value
      to_port   = ingress.value
      protocol  = "tcp"
      self      = true
    }
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "monitoring" {
  ami                         = local.aws_ami_id
  instance_type               = var.aws_instance_type
  key_name                    = var.aws_key_name
  vpc_security_group_ids      = [aws_security_group.aiops.id]
  associate_public_ip_address = true

  # Room for the 4.4 GB GGUF model, the uv venv and the Nagios build.
  root_block_device {
    volume_size = 20
    volume_type = "gp3"
  }

  tags = {
    Name    = "aiops-monitoring"
    Project = "aiops"
  }

  # The most_recent AMI lookup drifts; never let it replace a running host.
  lifecycle {
    ignore_changes = [ami]
  }
}

resource "aws_instance" "target" {
  ami                         = local.aws_ami_id
  instance_type               = var.aws_instance_type
  key_name                    = var.aws_key_name
  vpc_security_group_ids      = [aws_security_group.aiops.id]
  associate_public_ip_address = true

  tags = {
    Name    = "aiops-target"
    Project = "aiops"
  }

  # The most_recent AMI lookup drifts; never let it replace a running host.
  lifecycle {
    ignore_changes = [ami]
  }
}
