## Example Event

```json
{
  "incident": {
    "condition_name": "MySQL replication delay is too high",
    "documentation": {
      "content": "Some error message\n",
      "mime_type": "text/markdown",
      "subject": "[ALERT - Critical] MySQL replica is lagging behind the primary"
    },
    "ended_at": None,
    "incident_id": "0.abcdefghijkl",
    "metadata": {
      "system_labels": {},
      "user_labels": {}
    },
    "metric": {
      "displayName": "Replica lag",
      "labels": {
        "value": "125.0"
      },
      "type": "cloudsql.googleapis.com/database/mysql/replication/seconds_behind_master"
    },
    "policy_name": "[MySQL] Replication Delay",
    "resource": {
      "labels": {},
      "type": "cloudsql_database"
    },
    "resource_id": "",
    "resource_name": "__missing__",
    "resource_type_display_name": "",
    "scoping_project_id": "my-project",
    "scoping_project_number": 123456789012,
    "severity": "Critical",
    "started_at": 1734448850,
    "state": "open",
    "summary": "Condition \"MySQL replication delay is too high\" was true for the last 15m0s alert started.",
    "url": "https://console.cloud.google.com/monitoring/alerting/alerts/0.abcdefghijkl?channelType=cloud-pubsub&project=my-project"
  },
  "version": "1.2"
}
```
