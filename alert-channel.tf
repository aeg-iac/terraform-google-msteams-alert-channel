
resource "google_pubsub_topic" "main" {
  project = var.project_id
  name    = var.topic_name
  labels  = var.topic_labels
}

resource "google_pubsub_topic_iam_member" "main" {
  project = google_pubsub_topic.main.project
  topic   = google_pubsub_topic.main.name
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:service-${var.project_number}@gcp-sa-monitoring-notification.iam.gserviceaccount.com"
}

resource "google_monitoring_notification_channel" "main" {
  display_name = var.alert_channel_name
  type         = "pubsub"
  labels = {
    topic = google_pubsub_topic.main.id
  }
}
