terraform {
  required_providers {
    libvirt = {
      source  = "dmacvicar/libvirt"
      version = "~> 0.8.1"
    }
  }
}

provider "libvirt" {
  uri = var.libvirt_uri
}

locals {
  vms = toset(["monitoring", "target"])
}

resource "libvirt_pool" "aiops" {
  name = "aiops"
  type = "dir"
  target {
    path = "/var/lib/libvirt/images/aiops"
  }
}

resource "libvirt_volume" "base" {
  name   = "aiops-base.qcow2"
  pool   = libvirt_pool.aiops.name
  source = var.base_image_url
  format = "qcow2"
}

resource "libvirt_volume" "vm" {
  for_each       = local.vms
  name           = "aiops-${each.key}.qcow2"
  pool           = libvirt_pool.aiops.name
  base_volume_id = libvirt_volume.base.id
  format         = "qcow2"
}

resource "libvirt_cloudinit_disk" "vm" {
  for_each  = local.vms
  name      = "aiops-${each.key}-cloudinit.iso"
  pool      = libvirt_pool.aiops.name
  user_data = <<-EOT
    #cloud-config
    hostname: aiops-${each.key}
    ssh_authorized_keys:
      - ${var.ssh_public_key}
  EOT
}

resource "libvirt_network" "aiops" {
  name      = "aiops-net"
  mode      = "nat"
  domain    = "aiops.local"
  addresses = [var.network_cidr]
  dhcp {
    enabled = true
  }
}

resource "libvirt_domain" "vm" {
  for_each   = local.vms
  name       = "aiops-${each.key}"
  memory     = var.vm_memory_mb
  vcpu       = var.vm_vcpu
  cloudinit  = libvirt_cloudinit_disk.vm[each.key].id
  qemu_agent = true

  network_interface {
    network_id     = libvirt_network.aiops.id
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
