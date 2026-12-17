# terraform-google-msteams-alert-channel

This Terraform module will create a monitoring alert channel for Google Cloud Monitoring to send alerts to MS Teams.

```mermaid
flowchart LR
  alert(GCP Alert)
  style alert stroke-dasharray: 5 5

  subgraph m1["[terraform-google-msteams-alert-channel]"]
    channel(Alert Channel)
    pubsub(Pub/Sub Topic)
    cloudfunction(Cloud Function)
    sa(Service Accoung)
  end
  style m1 stroke-dasharray: 5 5,white-space: nowrap

  webhook(((MS Teams<br>Webhook)))
  channel --> pubsub
  pubsub --> cloudfunction
  cloudfunction --> webhook
  sa -. attach .-> cloudfunction

  alert --> channel
```


## Variables

| Variable                            | Default Value |
|-------------------------------------|---------------|
| project_id                          | |
| project_number                      | |
| topic_name                          | |
| topic_labels                        | `{}` |
| cloud_function_name                 | |
| cloud_function_location             | |
| cloud_function_service_account_name | |
| msteams_webhook_secret              | |
| alert_channel_name                  | |
| build_args                          | `{}` (see [Override the build](#override-the-build)) |

## Resources

- `google_pubsub_topic.main`: Topic for Alert Channel
- `google_pubsub_topic_iam_member.main`: Grant publish permission to monitoring system
- `google_monitoring_notification_channel.main`: Create alert notification channe;
- `google_service_account.cf`: Create service for service account
- `google_secret_manager_secret_iam_member.cf`: Grant cloud function service account to get secrets
- `google_storage_bucket_object.cf_source`: Cloud Function source storage
- `google_cloudfunctions2_function.main`: Cloud Function
- `google_cloud_run_service_iam_member.cf`: Grant Pub/Sub service permission to call cloud function

## How to use

```tf
module "msteams_alert_channel_sys" {
  source = "git::https://github.com/aeg-iac/terraform-google-msteams-alert-channel.git?ref=v4.0.0"

  project_id = "my-project"
  project_number = "123456789012"
  topic_name = "gcp-monitoring-alerts-to-msteams"
  cloud_function_name = "gcp-monitoring-alerts-to-msteams"
  cloud_function_location = "asia-northeast1"
  cloud_function_service_account_name = "cf-gcp-monitoring-alerts-to-msteams"
  msteams_webhook_secret = "msteams_webhook_secret"
  alert_channel_name = "MS Teams System Alert Channel"
}
```

### Override the build

The module zips `cf-sources` and uploads it to the `gcf-v2-sources-<project number>-<location>` bucket that Cloud Functions creates automatically (the bucket must exist, see the error message of the pre-check). On every deploy Cloud Functions copies the source to `<cloud_function_name>/function-source.zip` in the same bucket, and Cloud Build builds from that copy and pushes the image to Artifact Registry. By default the build runs as the Cloud Build default service account of the project and pushes to the `gcf-artifacts` repository. If an organization policy blocks any of them, set `build_args`. Every field is optional, a field left out keeps the default.

```tf
module "msteams_alert_channel_sys" {
  # ...
  build_args = {
    build_service_account = "cf-builder@my-project.iam.gserviceaccount.com"
    docker_repository     = "my-docker-repo"
  }
}
```

- `build_service_account`: an email, or the full `projects/<project>/serviceAccounts/<email>`, the latter being required for a service account in another project.
- `docker_repository`: name of an existing Artifact Registry Docker repository in `cloud_function_location`, or the full `projects/<project>/locations/<location>/repositories/<name>`.
- This module does not manage the IAM or the repository for these. Before applying, grant: `roles/run.builder` to the build service account on the project, read access on the `gcf-v2-sources-<project number>-<location>` bucket (e.g. `roles/storage.objectViewer`) to the build service account, write access on the Artifact Registry repository (e.g. `roles/artifactregistry.writer`, on `gcf-artifacts` or on `docker_repository`) to the build service account, and `roles/iam.serviceAccountUser` on the build service account to whoever runs Terraform.
- Removing `build_service_account` or `docker_repository` later does not revert the function to the default: the provider treats these attributes as optional + computed and keeps the current value, so set the value you want explicitly.

### Alert documentation in the card

The card shows the `documentation` that the alert policy defines (`documentation { content, links }` of `google_monitoring_alert_policy`), so what an alert says about itself (which service, where to look) is written in the alert policy, not in this module.

- `content` is shown as text in the card. The variables in it (e.g. `${resource.label.service_name}`) are already expanded by Cloud Monitoring when the alert is sent.
- Each entry of `links` (up to 4) becomes a button next to "View incident".
- A policy without `documentation` shows no extra text or buttons.
- The text is rendered by MS Teams with a subset of markdown: bold, italic, bullet lists and links work; headings, tables and code blocks are shown as they are. Line breaks are normalized so that each line is its own paragraph.

## Release

### v1.0.0

* init
