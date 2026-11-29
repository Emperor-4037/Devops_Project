output "monitoring_ip" {
  description = "IP address of the monitoring host (Nagios + agent)."
  value       = try(libvirt_domain.vm["monitoring"].network_interface[0].addresses[0], null)
}

output "target_ip" {
  description = "IP address of the target host (nginx + NRPE)."
  value       = try(libvirt_domain.vm["target"].network_interface[0].addresses[0], null)
}
