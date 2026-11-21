provider_type     = "aws"
aws_region        = "ap-south1"
aws_instance_type = "t3.small"

# Optional: pin a specific AMI. Leave empty to auto-resolve the latest
# Ubuntu Server 24.04 LTS AMI in the region.
aws_ami = ""

# Existing EC2 key pair name in ap-south1
aws_key_name = ""

# Tighten this to your own IP/CIDR (SSH/HTTP/NRPE/agent are exposed)
allowed_cidr = "0.0.0.0/0"
