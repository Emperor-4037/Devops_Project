output "monitoring_ip" {
  description = "IP address of the monitoring host (Nagios + agent)."
  value       = aws_instance.monitoring.public_ip
}

output "target_ip" {
  description = "IP address of the target host (nginx + NRPE)."
  value       = aws_instance.target.public_ip
}

output "monitoring_private_ip" {
  description = "Private IP of the monitoring host (intra-VPC traffic)."
  value       = aws_instance.monitoring.private_ip
}

output "target_private_ip" {
  description = "Private IP of the target host (intra-VPC traffic)."
  value       = aws_instance.target.private_ip
}
