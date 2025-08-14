# Security Scanning CI/CD Pipeline

This GitLab CI/CD pipeline provides comprehensive security scanning for your codebase with automated PDF report generation and email notifications to commit authors.

## Features

- **Multi-tool Security Scanning**: Semgrep, GitLeaks, Grype, Checkov, Trivy, and more
- **AI-Powered Analysis**: DeepSeek AI scanner for advanced code analysis
- **PDF Report Generation**: Automated HTML to PDF conversion using WeasyPrint
- **Email Notifications**: Sends PDF reports to commit authors automatically
- **Slack Integration**: Optional Slack notifications for team awareness
- **Quality Gates**: Configurable thresholds for pipeline failure
- **Smart Scanning**: Fast scans for regular commits, deep scans for main branch

## Quick Setup

### 1. Required GitLab CI/CD Variables

Set these in your GitLab project settings under **Settings > CI/CD > Variables**:

#### Email Configuration (Required for PDF delivery)
```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@company.com
SMTP_PASSWORD=your-app-password
EMAIL_FROM=security-scanner@company.com
```

#### Optional Variables
```
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
STAGING_URL=https://your-staging-environment.com
FORCE_DEEP=true  # Force deep scanning on any branch
```

### 2. Runner Requirements

- GitLab Runner with Docker executor
- Sufficient disk space for Docker images and artifacts
- Network access to pull security scanning tools

### 3. File Structure

Ensure these files exist in your repository:
```
├── .gitlab-ci.yml           # Main CI configuration
├── config/
│   ├── cwe_map_min.json     # CWE mappings
│   └── owasp_top10_2021.json # OWASP mappings
├── scripts/
│   ├── requirements.txt      # Python dependencies
│   ├── aggregate_sarif.py    # SARIF aggregation
│   ├── generate_report.py    # HTML report generation
│   ├── generate_pdf.py       # PDF generation
│   ├── generate_email.py     # Email body generation
│   ├── notify_email.py       # Email sending
│   └── notify_slack.py       # Slack notifications
└── templates/
    ├── report.html.j2        # HTML report template
    └── style.css             # Report styling
```

## How It Works

### Pipeline Stages

1. **Prepare**: Detects file types and determines scan depth
2. **Lint**: Code quality checks (ESLint, Flake8, etc.)
3. **Fast Scanners**: Quick security scans (Semgrep, GitLeaks, etc.)
4. **Deep Scanners**: Comprehensive scans (CodeQL, Trivy, ZAP) - main branch only
5. **AI Scanner**: DeepSeek AI analysis - deep scans only
6. **Aggregate**: Combines all scan results into unified SARIF
7. **Report**: Generates HTML and PDF reports
8. **Notify**: Sends email to commit author and optional Slack notification

### Scan Triggers

- **Fast Scan**: Every commit on feature branches
- **Deep Scan**: Triggered when:
  - Commit is on main/default branch
  - Commit message contains `[deep]` tag
  - `FORCE_DEEP=true` variable is set

### Email Delivery

The pipeline automatically:
1. Extracts commit author email from Git history
2. Generates a comprehensive security report
3. Converts HTML report to PDF
4. Emails PDF report to the commit author
5. Includes scan summary and quality gate status

## Configuration

### Quality Gates

Modify these variables in `.gitlab-ci.yml`:
```yaml
QGATE_MAX_CRITICAL: "0"    # Max critical issues allowed
QGATE_MAX_HIGH: "0"        # Max high severity issues
QGATE_MAX_MEDIUM: "10"     # Max medium severity issues
```

### Email Template

Customize the email content by modifying `scripts/generate_email.py`.

### Report Styling

Update `templates/report.html.j2` and `templates/style.css` for custom report appearance.

## Troubleshooting

### Common Issues

1. **Docker daemon not available**
   - Ensure GitLab Runner has Docker executor enabled
   - Check runner configuration for Docker-in-Docker support

2. **Email delivery fails**
   - Verify SMTP credentials and settings
   - Check firewall rules for SMTP port access
   - Use app-specific passwords for Gmail/Outlook

3. **PDF generation fails**
   - WeasyPrint requires specific system fonts
   - Check HTML report validity before PDF conversion

4. **Missing scan results**
   - Verify Docker images are accessible
   - Check network connectivity for tool downloads
   - Review scanner-specific logs in artifacts

### Debug Mode

Enable verbose logging by adding to any job:
```yaml
variables:
  CI_DEBUG_TRACE: "true"
```

## Security Considerations

- Store sensitive variables (passwords, tokens) as **masked** and **protected**
- Use least-privilege SMTP accounts
- Regularly update scanner Docker images
- Review and validate scan results before acting on them

## Support

For issues or questions:
1. Check GitLab CI/CD logs and artifacts
2. Review scanner documentation for specific tools
3. Validate email/Slack webhook configurations
4. Contact your DevSecOps team

## License

This pipeline configuration is provided as-is for educational and internal use.