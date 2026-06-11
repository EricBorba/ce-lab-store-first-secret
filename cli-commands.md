# Lab M8.05 — CLI Commands Log

All commands executed during the lab, in chronological order.

---

## Step 1: Create the Secret

```bash
aws secretsmanager create-secret \
  --name lab/m8-05/db-credentials \
  --description "Lab M8-05: fictional DB credentials for the app" \
  --secret-string '{
    "username": "app_user",
    "password": "InitialPassword-v1!",
    "host": "mydb.cluster-abc.us-east-1.rds.amazonaws.com",
    "port": 5432,
    "database": "appdb"
  }'
```

---

## Step 2: Create the IAM Policy

```bash
aws iam create-policy \
  --policy-name lab-m8-05-secret-access \
  --description "Allow EC2 to read lab/m8-05/db-credentials from Secrets Manager" \
  --policy-document file://secret-access-policy.json
```

---

## Step 3: Create the IAM Role and Instance Profile

```bash
aws iam create-role \
  --role-name lab-m8-05-ec2-role \
  --assume-role-policy-document file://ec2-trust-policy.json \
  --description "EC2 role for lab M8-05: Secrets Manager access"

aws iam attach-role-policy \
  --role-name lab-m8-05-ec2-role \
  --policy-arn arn:aws:iam::871939031886:policy/lab-m8-05-secret-access

aws iam attach-role-policy \
  --role-name lab-m8-05-ec2-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore

aws iam create-instance-profile \
  --instance-profile-name lab-m8-05-instance-profile

aws iam add-role-to-instance-profile \
  --instance-profile-name lab-m8-05-instance-profile \
  --role-name lab-m8-05-ec2-role
```

---

## Step 4: Launch the EC2 Instance

```bash
AMI_ID=$(aws ec2 describe-images \
  --owners amazon \
  --filters "Name=name,Values=amzn2-ami-hvm-*-x86_64-gp2" "Name=state,Values=available" \
  --query "sort_by(Images, &CreationDate)[-1].ImageId" \
  --output text)
echo "Using AMI: $AMI_ID"

INSTANCE_ID=$(aws ec2 run-instances \
  --image-id $AMI_ID \
  --instance-type t3.micro \
  --iam-instance-profile Name=lab-m8-05-instance-profile \
  --subnet-id subnet-0e8ad1e586079db20 \
  --associate-public-ip-address \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=lab-m8-05-app},{Key=Lab,Value=M8-05}]' \
  --count 1 \
  --query "Instances[0].InstanceId" \
  --output text)
echo "Instance: $INSTANCE_ID"

aws ec2 wait instance-running --instance-ids $INSTANCE_ID
echo "Instance is running"
```

---

## Step 5: Connect via Session Manager and Set Up the App

```bash
# From local machine
aws ssm start-session --target i-03541eb2f4dec16a5
```

```bash
# Inside the SSM session (on EC2)
sudo yum update -y
sudo yum install -y python3 python3-pip
pip3 install boto3

cat > ~/app.py << 'PYTHON'
# (see app.py in repo)
PYTHON

python3 ~/app.py
```

---

## Step 6: Rotate the Secret

```bash
# From local machine
aws secretsmanager put-secret-value \
  --secret-id lab/m8-05/db-credentials \
  --secret-string '{"username":"app_user","password":"RotatedPassword-v2!","host":"mydb.cluster-abc.us-east-1.rds.amazonaws.com","port":5432,"database":"appdb"}'

# Back on EC2 (SSM session)
python3 ~/app.py
```

---

## Extra Mile A: Secret Versioning

```bash
# From local machine
aws secretsmanager list-secret-version-ids \
  --secret-id lab/m8-05/db-credentials

aws secretsmanager get-secret-value \
  --secret-id lab/m8-05/db-credentials \
  --version-stage AWSPREVIOUS

# On EC2 — test --version flag (see updated app.py)
python3 ~/app.py --version AWSCURRENT
python3 ~/app.py --version AWSPREVIOUS
```

---

## Cleanup

```bash
aws ec2 terminate-instances --instance-ids i-03541eb2f4dec16a5

aws secretsmanager delete-secret \
  --secret-id lab/m8-05/db-credentials \
  --recovery-window-in-days 7

aws iam remove-role-from-instance-profile \
  --instance-profile-name lab-m8-05-instance-profile \
  --role-name lab-m8-05-ec2-role

aws iam delete-instance-profile \
  --instance-profile-name lab-m8-05-instance-profile

aws iam detach-role-policy \
  --role-name lab-m8-05-ec2-role \
  --policy-arn arn:aws:iam::871939031886:policy/lab-m8-05-secret-access

aws iam detach-role-policy \
  --role-name lab-m8-05-ec2-role \
  --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore

aws iam delete-role --role-name lab-m8-05-ec2-role

aws iam delete-policy \
  --policy-arn arn:aws:iam::871939031886:policy/lab-m8-05-secret-access
```
