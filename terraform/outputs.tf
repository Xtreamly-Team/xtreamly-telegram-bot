output "artifact_registry_repository_url" {
  description = "The URL of the created Artifact Registry repository."
  value       = google_artifact_registry_repository.docker_repo.name
}

output "github_actions_service_account_email" {
  description = "The email of the service account for GitHub Actions. Only available if CI/CD integration is enabled."
  value       = var.enable_cicd_integration ? google_service_account.github_actions_sa[0].email : "CI/CD integration not enabled."
}

output "workload_identity_pool_name" {
  description = "The name of the Workload Identity Pool. Only available if CI/CD integration is enabled."
  value       = var.enable_cicd_integration ? google_iam_workload_identity_pool_provider.github_provider[0].name : "CI/CD integration not enabled."
}

output "bot_token_secret_name" {
  description = "The name of the secret where the bot token is stored."
  value       = google_secret_manager_secret.bot_token_secret.secret_id
}

output "bot_vm_ip" {
  description = "The external IP address of the bot VM."
  value       = google_compute_instance.bot_vm.network_interface[0].access_config[0].nat_ip
}
