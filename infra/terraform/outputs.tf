output "monitoring_ip" {
  description = "IP address of the monitoring host (Nagios + agent)."
  value       = aws_instance.monitoring.public_ip
}

output "target_ip" {
  description = "IP address of the target host (nginx + NRPE)."
  value       = aws_instance.target.public_ip
}
