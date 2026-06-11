import boto3
import json
import datetime
import argparse

def get_db_credentials(secret_name, region_name="us-east-1", version_stage="AWSCURRENT"):
    client = boto3.client("secretsmanager", region_name=region_name)
    response = client.get_secret_value(SecretId=secret_name, VersionStage=version_stage)
    return json.loads(response["SecretString"]), response["VersionId"]

def mask(value):
    if len(value) <= 4:
        return "****"
    return value[:2] + "*" * (len(value) - 4) + value[-2:]

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Retrieve DB credentials from Secrets Manager")
    parser.add_argument(
        "--version",
        choices=["AWSCURRENT", "AWSPREVIOUS"],
        default="AWSCURRENT",
        help="Secret version stage to retrieve (default: AWSCURRENT)"
    )
    args = parser.parse_args()

    SECRET_NAME = "lab/m8-05/db-credentials"

    print(f"\n{'='*50}")
    print(f"  Secrets Manager Demo — {datetime.datetime.now().strftime('%H:%M:%S')}")
    print(f"{'='*50}")

    print(f"\n[1] Retrieving secret from Secrets Manager (stage: {args.version})...")
    creds, version_id = get_db_credentials(SECRET_NAME, version_stage=args.version)

    print("\n[2] Connection info (password masked):")
    print(f"  Host:       {creds['host']}")
    print(f"  Port:       {creds['port']}")
    print(f"  Database:   {creds['database']}")
    print(f"  Username:   {creds['username']}")
    print(f"  Password:   {mask(creds['password'])}")

    print("\n[3] Authentication method:")
    print("   No hardcoded credentials — using EC2 IAM Instance Profile")
    print("   Credentials: retrieved at runtime from Secrets Manager")
    print(f"\n   Secret ARN:   {SECRET_NAME}")
    print(f"   Version ID:   {version_id}")
    print(f"   Version stage: {args.version}")
    print(f"\n{'='*50}\n")
