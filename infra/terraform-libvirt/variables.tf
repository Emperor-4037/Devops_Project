variable "libvirt_uri" {
  type    = string
  default = "qemu:///system"
}

variable "base_image_url" {
  description = "URL of the cloud base image used for local VMs."
  type        = string
  default     = "https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img"
}

variable "network_cidr" {
  type    = string
  default = "192.168.100.0/24"
}

variable "ssh_public_key" {
  description = "SSH public key injected via cloud-init."
  type        = string
  default     = ""
}

variable "vm_memory_mb" {
  type    = number
  default = 2048
}

variable "vm_vcpu" {
  type    = number
  default = 2
}
