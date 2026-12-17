
terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}


variable "project_id" {
  description = "Project ID where the resources will be created"
  type        = string
}

variable "project_number" {
  description = "Project number where the resources will be created"
  type        = string
}

variable "topic_name" {
  description = "Name of topic for monitoring alert channel"
  type        = string
}

variable "topic_labels" {
  description = "Labels of topic to monitoring alert channel"
  type        = map(string)
  default     = {}
}

variable "cloud_function_name" {
  description = "Cloud function name to handle alert message"
  type        = string
}

variable "cloud_function_location" {
  description = "Cloud function location to handle alert message"
  type        = string
}

variable "cloud_function_service_account_name" {
  description = "Cloud function service account name to handle alert message"
  type        = string
}

variable "msteams_webhook_secret" {
  type        = string
  description = "Secret name in secret manager"
}

variable "alert_channel_name" {
  type        = string
  description = "Alert channel name"
}

variable "build_args" {
  description = <<-EOT
    Overrides of the Cloud Function build, each one defaults to the Cloud Functions default when null:
    - build_service_account: service account used by Cloud Build, an email or projects/<project>/serviceAccounts/<email>
    - docker_repository: Artifact Registry repository to push the built image to, a repository name in cloud_function_location or projects/<project>/locations/<location>/repositories/<name>
  EOT
  type = object({
    build_service_account = optional(string)
    docker_repository     = optional(string)
  })
  default  = {}
  nullable = false
}

output "alert_channel_id" {
  value = google_monitoring_notification_channel.main.id
}
