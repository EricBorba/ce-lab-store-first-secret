# Lab M8.05 Report — EC2 App with Secrets Manager

## Architecture Summary

A fictional database password is stored as a JSON secret in AWS Secrets Manager under the path `lab/m8-05/db-credentials`. The secret contains five fields: username, password, host, port, and database.

An IAM policy (`lab-m8-05-secret-access`) grants only `GetSecretValue` and `DescribeSecret` on the exact secret ARN — no wildcard, no other actions. That policy is attached to an IAM role (`lab-m8-05-ec2-role`) with a trust policy that allows EC2 to assume it. The role is then wrapped in an instance profile and attached to the EC2 instance at launch.

When the Python app runs on EC2, boto3 automatically obtains temporary credentials from the Instance Metadata Service (IMDS) — no `AWS_ACCESS_KEY_ID` or `.env` file involved. It calls Secrets Manager's `GetSecretValue` API and parses the JSON string at runtime, so every invocation fetches the current version of the secret.

## Step-by-Step Evidence

### Step 1 — Secret Created in Secrets Manager

![Secret created](screenshots/01-secret-created.png)

Secret `lab/m8-05/db-credentials` created with all 5 fields (username, password, host, port, database).

---

### Step 2 — IAM Policy Created (Least Privilege)

![IAM policy created](screenshots/02-iam-policy-created.png)

Policy `lab-m8-05-secret-access` scoped to the exact secret ARN — `GetSecretValue` and `DescribeSecret` only.

---

### Step 3 — IAM Role, Policy Attachments, and Instance Profile

![IAM role and instance profile](screenshots/03-iam-role-and-instance-profile.png)

Role `lab-m8-05-ec2-role` created with EC2 trust policy. Both `lab-m8-05-secret-access` and `AmazonSSMManagedInstanceCore` attached. Instance profile created and role added to it.

---

### Step 4 — EC2 Instance Launched with Instance Profile

![EC2 instance launched](screenshots/04-ec2-instance-launched.png)

Instance `i-03541eb2f4dec16a5` (t3.micro, Amazon Linux 2) launched with the instance profile attached. No key pair used — access via Session Manager only.

---

### Step 5 — Session Manager Connection and boto3 Setup

![SSM session setup](screenshots/05-ssm-session-setup.png)

Connected to the instance via AWS SSM Session Manager. Python 3 and pip were already installed; boto3 installed via pip3.

---

### Step 6 — App Output Before Rotation

![App output before rotation](screenshots/06-app-output-before-rotation.png)

App retrieved credentials from Secrets Manager via the IAM Instance Profile. Password masked as `In***************1!` — showing first 2 and last 2 characters of `InitialPassword-v1!`.

---

### Step 7 — Secret Rotated

![Secret rotated](screenshots/07-secret-rotated.png)

Secret updated from local machine using `put-secret-value`. New `VersionId` issued, stage set to `AWSCURRENT`.

---

### Step 8 — App Output After Rotation

![App output after rotation](screenshots/08-app-output-after-rotation.png)

App re-run on EC2 with no restart. Password now masked as `Ro***************2!` — confirming it fetched the new `RotatedPassword-v2!` value automatically.

---

## Extra Mile — Option A: Secret Versioning

AWS Secrets Manager automatically retains the previous version of a secret after rotation, tagged as `AWSPREVIOUS`. This allows rollback or graceful migration without storing the old credential anywhere.

### Version IDs

![Secret version IDs](screenshots/09-secret-version-ids.png)

| Version Stage | Version ID | Password |
|---|---|---|
| `AWSCURRENT` | `31c63ab5-3177-49bf-b1b4-4f9b07318837` | `RotatedPassword-v2!` |
| `AWSPREVIOUS` | `ad63c2c7-4bc6-4bb8-8245-42d569ddf86f` | `InitialPassword-v1!` |

### App with `--version` Flag

`app.py` was updated to accept `--version AWSCURRENT` or `--version AWSPREVIOUS` via `argparse`. Both version stages retrieved successfully from the EC2 instance:

![App version flag both](screenshots/10-app-version-flag-both.png)

**When would you need `AWSPREVIOUS`?**
During a rotation, an existing service may still be running with old credentials (e.g., a connection pool established before the rotation). `AWSPREVIOUS` lets a rollback script or a secondary service retrieve the prior password directly from Secrets Manager — no need to store it externally. It remains available until the next rotation overwrites it.

---

## IAM Role: Least Privilege Analysis

| Permission | Granted? | Why |
|---|---|---|
| `secretsmanager:GetSecretValue` on this secret | ✅ Yes | Needed to read the secret value |
| `secretsmanager:DescribeSecret` on this secret | ✅ Yes | Needed to inspect secret metadata |
| `secretsmanager:GetSecretValue` on all secrets | ❌ No | Only this secret is in scope |
| `secretsmanager:DeleteSecret` | ❌ No | App doesn't need to delete secrets |
| `iam:*` | ❌ No | App has no IAM permissions |
| `ssm:*` (broad) | ❌ No | SSM access is scoped to managed instance core only |

## Rotation Evidence

**Before rotation:**
- Password visible characters: `In` (start) + `1!` (end) → `In***************1!`

**After rotation:**
- Password visible characters: `Ro` (start) + `2!` (end) → `Ro***************2!`

The app fetched the updated secret on the next run with no restart or redeployment — confirming that credentials are retrieved fresh at runtime from Secrets Manager.

## Reflection Questions

**1. Why is an IAM role safer than putting `AWS_ACCESS_KEY_ID` in a `.env` file on the EC2 instance?**

Access keys in a `.env` file are static, long-lived credentials that can be leaked through logs, backups, git commits, or anyone with shell access to the instance. An IAM role issues short-lived temporary credentials through IMDS that rotate automatically every few hours. If an instance is compromised, the blast radius is limited to what the role allows, and the credentials expire on their own with no manual rotation required.

**2. What would happen if the application cached the secret at startup and the secret was rotated?**

The app would continue using the old (stale) credentials until it was restarted. If the old password was invalidated on the database side, every request would fail with an authentication error. This is why it's important to either fetch the secret on every call (as this app does) or implement a cache with a short TTL and catch authentication errors to trigger a cache refresh.

**3. How would this pattern change if you needed to call Secrets Manager from a Lambda function instead of EC2?**

The pattern is nearly identical — Lambda also uses an IAM execution role that is assumed automatically at invocation time. The trust policy would change from `ec2.amazonaws.com` to `lambda.amazonaws.com`, and there is no instance profile needed (Lambda attaches the role directly). The Python code using `boto3` would remain unchanged. One extra consideration: Lambda's execution environment can be reused across invocations, so caching the secret in a module-level variable with a TTL is a common pattern to reduce Secrets Manager API calls and latency.
