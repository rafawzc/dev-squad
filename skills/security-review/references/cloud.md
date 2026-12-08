# Cloud and Infrastructure Security

Companion to the security-review skill. Use when deploying to cloud platforms, writing infrastructure as code, configuring IAM, CI/CD pipelines, logging, CDN/WAF, or backups.

## 1. IAM and access control

Grant the minimum actions on the minimum resources.

```yaml
# GOOD: specific actions, specific bucket
permissions: [s3:GetObject, s3:ListBucket]
resources:   [arn:aws:s3:::my-bucket/*]

# BAD: wildcard everything
permissions: [s3:*]
resources:   ["*"]
```

- [ ] No root/owner account used for day-to-day or production operations
- [ ] MFA on all privileged human accounts
- [ ] Workloads use roles / workload identity, not long-lived access keys
- [ ] Policies follow least privilege; no `*` actions on `*` resources
- [ ] Periodic access reviews; unused credentials removed

## 2. Secrets

- [ ] Secrets in a managed store (cloud secrets manager, platform secret store), not in code or images
- [ ] Automatic rotation for database credentials; API keys rotated on a schedule
- [ ] Access to secrets is audited
- [ ] No secrets in logs, error messages, build output, or container layers

## 3. Network

```hcl
# GOOD: HTTPS from inside the VPC only
ingress {
  from_port   = 443
  to_port     = 443
  protocol    = "tcp"
  cidr_blocks = ["10.0.0.0/16"]
}
# BAD: all ports open to the internet
ingress { from_port = 0, to_port = 65535, protocol = "tcp", cidr_blocks = ["0.0.0.0/0"] }
```

- [ ] Databases and caches not publicly accessible (`publicly_accessible = false`)
- [ ] SSH/RDP restricted to VPN or bastion, or disabled in favor of session managers
- [ ] Security groups / firewall rules least-privilege, ingress and egress
- [ ] Storage buckets private by default; access via explicit policies, never public ACLs
- [ ] Flow logs enabled for sensitive networks

## 4. Logging and monitoring

- [ ] Security events logged as structured records (type, user ID, IP, result), never with secrets or payloads
- [ ] Logging enabled for all services and the cloud control plane (audit trail)
- [ ] Failed logins, permission denials, and admin actions logged
- [ ] Retention meets requirements (commonly 90+ days)
- [ ] Alerts on anomalies (spikes in auth failures, IAM changes, unusual egress)
- [ ] Logs centralized and protected from tampering or deletion by app roles

## 5. CI/CD pipeline

```yaml
jobs:
  deploy:
    permissions:
      contents: read          # minimal token scope
      id-token: write         # OIDC to cloud, no stored keys
    steps:
      - uses: actions/checkout@v4   # pin third-party actions to a commit SHA
      - run: npm ci && npm audit --audit-level=high
      - run: govulncheck ./...
```

- [ ] OIDC federation to the cloud instead of long-lived credentials in CI secrets
- [ ] Pipeline token scoped to minimum permissions
- [ ] Secret scanning, dependency scanning, and container image scanning in CI
- [ ] Third-party actions/images pinned to digests or SHAs
- [ ] Branch protection: required review and passing checks before merge
- [ ] Reproducible builds from lock files

## 6. CDN, edge, and HTTP headers

- [ ] WAF enabled with managed OWASP rules; rate limiting and bot protection at the edge
- [ ] DDoS protection enabled
- [ ] TLS everywhere; strict mode between CDN and origin
- [ ] Security headers: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, CSP with `frame-ancestors`
- [ ] Origin not directly reachable bypassing the CDN/WAF

## 7. Backup and disaster recovery

```hcl
resource "aws_db_instance" "main" {
  backup_retention_period = 30
  deletion_protection     = true
  publicly_accessible     = false
  storage_encrypted       = true
}
```

- [ ] Automated backups with retention matching requirements
- [ ] Point-in-time recovery enabled for primary databases
- [ ] Restore tested regularly (an untested backup is not a backup)
- [ ] RPO/RTO defined; DR runbook documented
- [ ] Deletion protection on critical resources

## Pre-deployment cloud checklist

- [ ] IAM: no root use, MFA, least privilege, roles over keys
- [ ] Secrets: managed store with rotation
- [ ] Network: no public databases or buckets; restricted admin ports
- [ ] Logging: enabled, retained, alerting configured
- [ ] CI/CD: OIDC, scoped tokens, scanning, pinned dependencies
- [ ] Edge: WAF, rate limiting, TLS, security headers
- [ ] Encryption: at rest and in transit
- [ ] Backups: automated and restore-tested
- [ ] Compliance requirements (GDPR, HIPAA, etc.) identified if applicable
- [ ] Incident response plan and runbooks exist

References: CIS Benchmarks, cloud provider security best-practice guides, OWASP Cloud Security.
