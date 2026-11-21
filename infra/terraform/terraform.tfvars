provider_type     = "aws"
aws_region        = "ap-south-1"
# t3.large is the minimum for a 4.4 GB Qwen 7B Q4 GGUF; use t3.xlarge
# (16 GB) for stable CPU inference.
aws_instance_type = "t3.large"

# Optional: pin a specific AMI. Leave empty to auto-resolve the latest
# Ubuntu Server 24.04 LTS AMI in the region.
aws_ami = ""

# Existing EC2 key pair name in ap-south-1
aws_key_name = ""

# Replace with your public IP/32 or a trusted CIDR. Do NOT leave 0.0.0.0/0.
allowed_cidr = ""
