
locals {
  cf_source_bucket_name = "gcf-v2-sources-${var.project_number}-${var.cloud_function_location}"

  build_service_account = (
    var.build_args.build_service_account == null ? null :
    startswith(var.build_args.build_service_account, "projects/") ? var.build_args.build_service_account :
    "projects/${var.project_id}/serviceAccounts/${var.build_args.build_service_account}"
  )

  docker_repository = (
    var.build_args.docker_repository == null ? null :
    startswith(var.build_args.docker_repository, "projects/") ? var.build_args.docker_repository :
    "projects/${var.project_id}/locations/${var.cloud_function_location}/repositories/${var.build_args.docker_repository}"
  )
}

# Listing (instead of reading) the bucket returns an empty list when it does not exist, instead of failing,
# so that only "not found" gets the custom message. Auth / permission errors are still reported by the provider.
data "google_storage_buckets" "cf_source_bucket_lookup" {
  project = var.project_id
  prefix  = local.cf_source_bucket_name

  lifecycle {
    postcondition {
      condition     = contains([for b in self.buckets : b.name], local.cf_source_bucket_name)
      error_message = "Bucket ${local.cf_source_bucket_name} not found in project ${var.project_id}, this bucket can not be managed by Terraform, please create it manually by: `gcloud storage buckets create gs://${local.cf_source_bucket_name} --location=${var.cloud_function_location} --project=${var.project_id}`"
    }
  }
}

data "archive_file" "cf_source" {
  type        = "zip"
  source_dir  = "${path.module}/cf-sources"
  output_path = "${path.root}/.terraform/tmp/cf-source-${var.project_number}-${var.cloud_function_location}-${var.cloud_function_name}.zip"
}

data "google_secret_manager_secret" "msteams_webhook" {
  secret_id = var.msteams_webhook_secret
}
