#!/usr/bin/env python3
"""
Generate email body for security scan notifications
"""
import argparse
import json
import pathlib
from datetime import datetime

def load_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
    except Exception:
        return {}

def main():
    parser = argparse.ArgumentParser(description='Generate email body for security scan')
    parser.add_argument('--summary', required=True, help='Summary JSON file')
    parser.add_argument('--commit-info', required=True, help='Commit info JSON file')
    parser.add_argument('--ai-summary', required=True, help='AI summary markdown file')
    parser.add_argument('--gate-status', required=True, help='Quality gate status (PASSED/FAILED)')
    parser.add_argument('--output', required=True, help='Output email body file')
    args = parser.parse_args()
    
    # Load data
    summary = load_json(args.summary)
    commit_info = load_json(args.commit_info)
    
    # Load AI summary
    ai_summary = ""
    try:
        ai_summary = pathlib.Path(args.ai_summary).read_text(encoding='utf-8')
    except Exception:
        ai_summary = "AI summary not available"
    
    # Extract metrics
    kpis = summary.get('kpis', {})
    critical = kpis.get('new_high', 0)
    high = kpis.get('new_medium', 0) 
    medium = kpis.get('new_low', 0)
    total = kpis.get('total', 0)
    
    # Generate status emoji
    status_emoji = "✅" if args.gate_status == "PASSED" else "❌"
    
    # Generate email body
    email_body = f"""Security Scan Report {status_emoji}

Project: {commit_info.get('project', 'Unknown')}
Branch: {commit_info.get('branch', 'Unknown')}
Commit: {commit_info.get('commit_sha', 'Unknown')[:8]}
Author: {commit_info.get('commit_author', 'Unknown')}
Pipeline: {commit_info.get('pipeline_url', 'N/A')}

Quality Gate Status: {args.gate_status} {status_emoji}

Security Findings Summary:
• Critical/High Severity: {critical}
• Medium Severity: {high}
• Low/Info: {medium}
• Total Issues: {total}

Commit Message:
{commit_info.get('commit_message', 'No message')}

{ai_summary}

---
Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}

Please review the attached PDF report for detailed findings.
For questions, contact your DevSecOps team.
"""
    
    # Write email body
    pathlib.Path(args.output).write_text(email_body, encoding='utf-8')
    print(f"✅ Email body generated: {args.output}")

if __name__ == '__main__':
    main()