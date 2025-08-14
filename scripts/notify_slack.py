#!/usr/bin/env python3
"""
Send Slack notification for security scan results
"""
import argparse
import requests
import json
import pathlib

def load_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    except Exception:
        return {}

def main():
    parser = argparse.ArgumentParser(description='Send Slack notification')
    parser.add_argument('--webhook-url', required=True, help='Slack webhook URL')
    parser.add_argument('--summary', required=True, help='Summary JSON file')
    parser.add_argument('--commit-info', required=True, help='Commit info JSON file')
    parser.add_argument('--gate-status', required=True, help='Quality gate status')
    parser.add_argument('--pipeline-url', required=True, help='Pipeline URL')
    args = parser.parse_args()

    # Load data
    summary = load_json(args.summary)
    commit_info = load_json(args.commit_info)
    
    # Extract metrics
    kpis = summary.get('kpis', {})
    critical = kpis.get('new_high', 0)
    high = kpis.get('new_medium', 0)
    medium = kpis.get('new_low', 0)
    total = kpis.get('total', 0)
    
    # Determine color and emoji
    if args.gate_status == "FAILED":
        color = "danger"
        emoji = ":x:"
    else:
        color = "good"
        emoji = ":white_check_mark:"
    
    # Create Slack message
    message = {
        "username": "Security Scanner",
        "icon_emoji": ":shield:",
        "attachments": [
            {
                "color": color,
                "title": f"Security Scan Report {emoji}",
                "title_link": args.pipeline_url,
                "fields": [
                    {
                        "title": "Project",
                        "value": commit_info.get('project', 'Unknown'),
                        "short": True
                    },
                    {
                        "title": "Branch",
                        "value": commit_info.get('branch', 'Unknown'),
                        "short": True
                    },
                    {
                        "title": "Quality Gate",
                        "value": f"{args.gate_status} {emoji}",
                        "short": True
                    },
                    {
                        "title": "Total Issues",
                        "value": str(total),
                        "short": True
                    },
                    {
                        "title": "Critical/High",
                        "value": str(critical),
                        "short": True
                    },
                    {
                        "title": "Medium",
                        "value": str(high),
                        "short": True
                    }
                ],
                "footer": f"Commit: {commit_info.get('commit_sha', 'Unknown')[:8]} by {commit_info.get('commit_author', 'Unknown')}",
                "ts": int(commit_info.get('timestamp', 0)) if commit_info.get('timestamp') else None
            }
        ]
    }
    
    # Send to Slack
    try:
        response = requests.post(args.webhook_url, json=message, timeout=30)
        response.raise_for_status()
        print("✅ Slack notification sent successfully")
        return 0
    except Exception as e:
        print(f"❌ Failed to send Slack notification: {e}")
        return 1

if __name__ == '__main__':
    exit(main())
