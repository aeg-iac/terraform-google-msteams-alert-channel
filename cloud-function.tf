
resource "google_storage_bucket_object" "cf_source" {
  name   = "${var.cloud_function_name}/cf-source-by-tf-${data.archive_file.cf_source.output_sha256}.zip"
  bucket = local.cf_source_bucket_name
  source = data.archive_file.cf_source.output_path

  # Fails with the "bucket not found" message before anything is planned against a missing bucket.
  depends_on = [data.google_storage_buckets.cf_source_bucket_lookup]
}

resource "google_service_account" "cf" {
  account_id   = var.cloud_function_service_account_name
  display_name = "Cloud function service account to handle alert message"
}

resource "google_secret_manager_secret_iam_member" "cf" {
  project   = data.google_secret_manager_secret.msteams_webhook.project
  secret_id = data.google_secret_manager_secret.msteams_webhook.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.cf.member
}

resource "google_cloudfunctions2_function" "main" {
  name        = var.cloud_function_name
  description = "Send alert message to MS Teams from Pub/Sub ${var.topic_name} topic"
  location    = var.cloud_function_location

  build_config {
    runtime           = "python311"
    entry_point       = "main"
    service_account   = local.build_service_account
    docker_repository = local.docker_repository

    source {
      storage_source {
        bucket = google_storage_bucket_object.cf_source.bucket
        object = google_storage_bucket_object.cf_source.name
      }
    }
  }

  service_config {
    service_account_email          = google_service_account.cf.email
    all_traffic_on_latest_revision = true
    ingress_settings               = "ALLOW_ALL"

    max_instance_count               = 2
    max_instance_request_concurrency = 1

    available_cpu    = 0.167
    available_memory = "256Mi"

    timeout_seconds = 60

    secret_environment_variables {
      key        = "MS_TEAMS_WEBHOOK"
      project_id = var.project_id
      secret     = data.google_secret_manager_secret.msteams_webhook.secret_id
      version    = "latest"
    }
  }

  event_trigger {
    event_type            = "google.cloud.pubsub.topic.v1.messagePublished"
    retry_policy          = "RETRY_POLICY_RETRY"
    pubsub_topic          = google_pubsub_topic.main.id
    service_account_email = google_service_account.cf.email
    trigger_region        = var.cloud_function_location
  }

  depends_on = [
    google_pubsub_topic.main,
    google_secret_manager_secret_iam_member.cf
  ]
}

resource "google_cloud_run_service_iam_member" "cf" {
  location = google_cloudfunctions2_function.main.location
  project  = google_cloudfunctions2_function.main.project
  service  = google_cloudfunctions2_function.main.name
  role     = "roles/run.invoker"
  member   = google_service_account.cf.member
}
