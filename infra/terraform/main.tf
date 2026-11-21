terraform {
  required_providers {
    libvirt = {
      source  = "dmacvicar/libvirt"
      version = "~> 0.8.1"
    }
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "libvirt" {
  uri = var.libvirt_uri
}

provider "aws" {
  region = var.aws_region
}

locals {
  is_local = var.provider_type == "local"
  is_aws   = var.provider_type == "aws"
  vms      = toset(["monitoring", "target"])
}

# ---------------- local (libvirt) ----------------

resource "libvirt_pool" "aiops" {
  count = local.is_local ? 1 : 0
  name  = "aiops"
  type  = "dir"
  target {
    path = "/var/lib/libvirt/images/aiops"
  }
}

resource "libvirt_volume" "base" {
  count  = local.is_local ? 1 : 0
  name   = "aiops-base.qcow2"
  pool   = libvirt_pool.aiops[0].name
  source = var.base_image_url
  format = "qcow2"
}

resource "libvirt_volume" "vm" {
  for_each       = local.is_local ? local.vms : toset([])
  name           = "aiops-${each.key}.qcow2"
  pool           = libvirt_pool.aiops[0].name
  base_volume_id = libvirt_volume.base[0].id
  format         = "qcow2"
}

resource "libvirt_cloudinit_disk" "vm" {
  for_each  = local.is_local ? local.vms : toset([])
  name      = "aiops-${each.key}-cloudinit.iso"
  pool      = libvirt_pool.aiops[0].name
  user_data = <<-EOT
    #cloud-config
    hostname: aiops-${each.key}
    ssh_authorized_keys:
      - ${var.ssh_public_key}
  EOT
}

resource "libvirt_network" "aiops" {
  count     = local.is_local ? 1 : 0
  name      = "aiops-net"
  mode      = "nat"
  domain    = "aiops.local"
  addresses = [var.network_cidr]
  dhcp {
    enabled = true
  }
}

resource "libvirt_domain" "vm" {
  for_each   = local.is_local ? local.vms : toset([])
  name       = "aiops-${each.key}"
  memory     = var.vm_memory_mb
  vcpu       = var.vm_vcpu
  cloudinit  = libvirt_cloudinit_disk.vm[each.key].id
  qemu_agent = true

  network_interface {
    network_id     = libvirt_network.aiops[0].id
    wait_for_lease = true
  }

  disk {
    volume_id = libvirt_volume.vm[each.key].id
  }

  console {
    type        = "pty"
    target_type = "serial"
    target_port = "0"
  }
}

# ---------------- AWS ----------------

data "aws_ami" "ubuntu" {
  count       = local.is_aws ? 1 : 0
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
  aws_ami_id = local.is_aws ? (var.aws_ami != "" ? var.aws_ami : data.aws_ami.ubuntu[0].id) : ""
}

resource "aws_security_group" "aiops" {
  count       = local.is_aws ? 1 : 0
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

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "monitoring" {
  count                       = local.is_aws ? 1 : 0
  ami                         = local.aws_ami_id
  instance_type               = var.aws_instance_type
  key_name                    = var.aws_key_name
  vpc_security_group_ids      = [aws_security_group.aiops[0].id]
  associate_public_ip_address = true

  tags = {
    Name    = "aiops-monitoring"
    Project = "aiops"
  }
}

resource "aws_instance" "target" {
  count                       = local.is_aws ? 1 : 0
  ami                         = local.aws_ami_id
  instance_type               = var.aws_instance_type
  key_name                    = var.aws_key_name
  vpc_security_group_ids      = [aws_security_group.aiops[0].id]
  associate_public_ip_address = true

  tags = {
    Name    = "aiops-target"
    Project = "aiops"
  }
}
