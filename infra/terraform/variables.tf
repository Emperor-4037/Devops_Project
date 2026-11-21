variable "provider_type" {
  description = "Which backend to provision: local libvirt VMs or AWS EC2."
  type        = string
  default     = "local"
  validation {
    condition     = contains(["local", "aws"], var.provider_type)
    error_message = "provider_type must be \"local\" or \"aws\"."
  }
}

# ---- local (libvirt) ----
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

# ---- AWS ----
variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "aws_ami" {
  description = "AMI ID for EC2 instances."
  type        = string
  default     = ""
}

variable "aws_instance_type" {
  type    = string
  default = "t3.small"
}

variable "aws_key_name" {
  description = "Existing EC2 key pair name."
  type        = string
  default     = ""
  validation {
    condition     = var.provider_type != "aws" || length(var.aws_key_name) > 0
    error_message = "aws_key_name is required when provider_type is \"aws\"."
  }
}

variable "allowed_cidr" {
  description = "CIDR allowed to reach the instances (SSH/HTTP/NRPE/agent)."
  type        = string
  default     = ""
  validation {
    condition     = var.provider_type != "aws" || can(cidrhost(var.allowed_cidr, 0))
    error_message = "allowed_cidr must be a valid CIDR when provider_type is \"aws\"."
  }
}
