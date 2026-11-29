aws_region = "ap-south-1"
# m7i-flex.large (2 vCPU, 8 GB) fits the 4.4 GB Qwen 7B Q4 GGUF, with
# limited headroom; keep N_CTX small.
aws_instance_type = "m7i-flex.large"

# Optional: pin a specific AMI. Leave empty to auto-resolve the latest
# Ubuntu Server 24.04 LTS AMI in the region.
aws_ami = ""

# Existing EC2 key pair name in ap-south-1
aws_key_name = "devops_project_key"

# Replace with your public IP/32 or a trusted CIDR. Do NOT leave 0.0.0.0/0.
allowed_cidr = "128.185.168.207/32"
