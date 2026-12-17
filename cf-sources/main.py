from dataclasses import dataclass, field
from datetime import datetime, timedelta
import inspect
import base64
import json
import os

import requests

JST_TZ_OFFSET = timedelta(hours=9)


@dataclass
class GCPAlertIncident:
    incident_id: str
    resource_id: str
    resource_name: str
    resource: dict
    resource_type_display_name: str
    metric: dict
    started_at: int
    policy_name: str
    condition_name: str
    url: str
    state: str
    ended_at: int
    summary: str
    documentation: dict = field(default_factory=dict)

    @property
    def is_ongoing(self):
        return self.state != 'closed'

    def get_metric_labels_tuples(self) -> dict:
        labels = self.metric.get('labels', {})
        return tuple((k, v) for k, v in labels.items())

    def formated_started_at(self) -> str:
        if self.started_at:
            dt = datetime.fromtimestamp(self.started_at) + JST_TZ_OFFSET
            return dt.strftime('%Y-%m-%d %H:%M:%S JST')
        else:
            return 'n/a'

    def formated_ended_at(self) -> str:
        if self.ended_at:
            dt = datetime.fromtimestamp(self.ended_at) + JST_TZ_OFFSET
            return dt.strftime('%Y-%m-%d %H:%M:%S JST')
        else:
            return 'n/a'

    def formated_duration(self) -> str:
        if self.started_at and self.ended_at:
            delta = self.ended_at - self.started_at
            if delta < 180:
                return f'{delta} sec'
            elif delta < 3600:
                return f'{delta // 60} min {delta % 60} sec'
            else:
                return f'{delta // 3600} hr {(delta % 3600) // 60} min {delta % 60} sec'
        else:
            return 'n/a'

    @classmethod
    def from_dict(cls, data: dict):
        return cls(**{
            k: v for k, v in data.items()
            if k in inspect.signature(cls).parameters
        })


@dataclass
class GCPAlertPubSubMessage:
    version: str
    incident: GCPAlertIncident = field(default_factory=GCPAlertIncident)

    @classmethod
    def from_dict(cls, data: dict):
        return GCPAlertPubSubMessage(version=data['version'],
                                     incident=GCPAlertIncident.from_dict(data['incident']))


def teams_markdown(text: str) -> str:
    # TextBlock renders a markdown subset (bold, italic, lists, links); a single newline is not a line break there
    return '\n\n'.join(line.rstrip() for line in text.splitlines() if line.strip())


def documentation_blocks(documentation) -> tuple:
    """Card parts for the documentation that the alert policy defines (its variables are already expanded).

    Returns (text block list, action list); both are empty when the policy has no documentation.
    """
    if not isinstance(documentation, dict):
        return [], []
    content = teams_markdown(documentation.get('content') or '')
    blocks = [{'type': 'TextBlock', 'wrap': True, 'spacing': 'Medium', 'text': content}] if content else []
    links = [l for l in (documentation.get('links') or []) if isinstance(l, dict) and l.get('URL')]
    actions = [{'type': 'Action.OpenUrl', 'title': l.get('DisplayName') or l['URL'], 'url': l['URL']}
               for l in links[:4]]  # Teams shows up to 6 actions; keep room for "View incident"
    return blocks, actions


def tmpl_ms_teams_adaptive_card(color: str, title: str, subtitle: str, message: str, evt_attrs: tuple,
                                metric_attrs: tuple, url: str, documentation: dict = None):
    doc_blocks, doc_actions = documentation_blocks(documentation)
    # Designer: https://amdesigner.azurewebsites.net/
    # color in ('Dark', 'Light', 'Accent', 'Good', 'Warning', 'Attention')
    return {
        'type': 'message',
        'attachments': [{
            'contentType': 'application/vnd.microsoft.card.adaptive',
            'summary': f'INCIDENT {title}',
            'content': {
                '$schema': 'http://adaptivecards.io/schemas/adaptive-card.json',
                'type': 'AdaptiveCard',
                'version': '1.4',
                'msteams': {
                    'width': 'full'
                },
                'body': [{
                    'type': 'TextBlock', 'wrap': True, 'weight': 'Bolder',
                    'text': title, 'color': color,
                }, {
                    'type': 'TextBlock', 'wrap': True, 'isSubtle': True, 'spacing': 'None',
                    'text': subtitle, 'color': color,
                }, {
                    'type': 'FactSet', 'spacing': 'Small',
                    'facts': tuple({'title': k, 'value': v} for k, v in evt_attrs),
                }, {
                    'type': 'FactSet', 'spacing': 'Small', 'separator': True,
                    'facts': tuple({'title': k, 'value': v} for k, v in metric_attrs),
                }, *doc_blocks, {
                    'type': 'TextBlock', 'wrap': True, 'spacing': 'Medium', 'size': 'Small',
                    'isSubtle': True, 'text': message
                }, {
                    'type': 'ActionSet',
                    'spacing': 'Small',
                    'actions': [*doc_actions, {'type': 'Action.OpenUrl',
                                               'title': 'View incident',
                                               'url': url}]
                }, {
                    'type': 'TextBlock', 'wrap': True, 'size': 'Small', 'weight': 'Lighter',
                    'text': 'This message is sent from GCP Cloud Function'
                }],
                'padding': 'None'
            }
        }]
    }


def generate_ongoing_pl(incident: GCPAlertIncident):
    return tmpl_ms_teams_adaptive_card(
        'Attention',
        f'{incident.policy_name} #{incident.incident_id}',
        incident.condition_name,
        incident.summary,
        (
            ('Status', incident.state),
            ('Started at', incident.formated_started_at()),
        ),
        incident.get_metric_labels_tuples(),
        incident.url,
        incident.documentation,
    )


def generate_closed_pl(incident: GCPAlertIncident):
    return tmpl_ms_teams_adaptive_card(
        'Good',
        f'{incident.policy_name} #{incident.incident_id}',
        incident.condition_name,
        incident.summary,
        (
            ('Status', incident.state),
            ('Started at', incident.formated_started_at()),
            ('Ended at', incident.formated_ended_at()),
            ('Duration', incident.formated_duration()),
        ),
        incident.get_metric_labels_tuples(),
        incident.url,
        incident.documentation,
    )


def main(event, context):
    """Triggered from a message on a Cloud Pub/Sub topic.
    Args:
         event (dict): Event payload.
         context (google.cloud.functions.Context): Metadata for the event.
    """
    try:
        pubsub_message = base64.b64decode(event['data']).decode('utf-8')
        print(f'GCP Alert Payload: {pubsub_message}')
        alert_mesg = json.loads(pubsub_message)
        mesg = GCPAlertPubSubMessage.from_dict(alert_mesg)
    except Exception:
        print(f'event context: {event}')
        raise

    ms_teams_pl = generate_ongoing_pl(mesg.incident) if mesg.incident.is_ongoing else generate_closed_pl(mesg.incident)
    requests.post(os.environ['MS_TEAMS_WEBHOOK'], json=ms_teams_pl)
