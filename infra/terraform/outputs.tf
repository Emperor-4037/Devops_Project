output "monitoring_ip" {
  description = "IP address of the monitoring host (Nagios + agent)."
  value = var.provider_type == "local" ? try(
    libvirt_domain.vm["monitoring"].network_interface[0].addresses[0], null
  ) : try(aws_instance.monitoring[0].public_ip, null)
}

output "target_ip" {
  description = "IP address of the target host (nginx + NRPE)."
  value = var.provider_type == "local" ? try(
    libvirt_domain.vm["target"].network_interface[0].addresses[0], null
  ) : try(aws_instance.target[0].public_ip, null)
}
