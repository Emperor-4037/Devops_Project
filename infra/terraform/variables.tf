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
    condition     = length(var.aws_key_name) > 0
    error_message = "aws_key_name must be set to an existing EC2 key pair name."
  }
}

variable "allowed_cidr" {
  description = "CIDR allowed to reach the instances (SSH/HTTP/NRPE/agent)."
  type        = string
  default     = ""
  validation {
    condition     = can(cidrhost(var.allowed_cidr, 0))
    error_message = "allowed_cidr must be a valid CIDR."
  }
}
