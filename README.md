# Lab M8.05 — EC2 App with Secrets Manager and IAM Roles

![AWS Secrets Manager](https://img.shields.io/badge/AWS-Secrets%20Manager-FF9900?logo=amazonaws&logoColor=white)
![AWS EC2](https://img.shields.io/badge/AWS-EC2%20t3.micro-FF9900?logo=amazonec2&logoColor=white)
![AWS IAM](https://img.shields.io/badge/AWS-IAM-DD344C?logo=amazonaws&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.7-3776AB?logo=python&logoColor=white)
![AWS SSM](https://img.shields.io/badge/AWS-Session%20Manager-FF9900?logo=amazonaws&logoColor=white)

End-to-end demo of the correct pattern for handling secrets in AWS: store credentials in Secrets Manager, grant least-privilege access via IAM role, and retrieve at runtime from EC2 — no hardcoded keys, no `.env` files.

## What's Built

- Secret in AWS Secrets Manager with fictional DB credentials
- IAM policy scoped to the exact secret ARN (`GetSecretValue` + `DescribeSecret` only)
- IAM role with EC2 trust policy + instance profile
- EC2 instance (Amazon Linux 2, t3.micro) connected via Session Manager (no key pair)
- Python app that retrieves and displays credentials with password masking
- Secret rotation demonstrated with app re-run confirming new value

## Files

| File | Description |
|------|-------------|
| `app.py` | Python app that retrieves secret from Secrets Manager via IAM role |
| `secret-access-policy.json` | Least-privilege IAM policy scoped to the secret ARN |
| `ec2-trust-policy.json` | EC2 trust policy allowing the instance to assume the role |
| `lab-report.md` | Architecture summary, IAM analysis, and reflection |
| `screenshots/` | Evidence screenshots |

## How It Works

```
EC2 Instance
  └── IAM Instance Profile (lab-m8-05-instance-profile)
        └── IAM Role (lab-m8-05-ec2-role)
              └── IAM Policy (lab-m8-05-secret-access)
                    └── secretsmanager:GetSecretValue → secret ARN only
```

The Python app uses boto3, which automatically picks up temporary credentials from the EC2 Instance Metadata Service (IMDS). No `AWS_ACCESS_KEY_ID` is ever set.

## Rotation

Secret rotation is simulated by updating the secret value via CLI. The app fetches fresh credentials on every run — no restart needed.
