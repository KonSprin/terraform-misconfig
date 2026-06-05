# Sample Terraform configuration with intentional misconfigurations
# For testing Checkov scanner

provider "aws" {
  region = "us-east-1"
}

# MISCONFIGURATION 1: S3 bucket with public ACL
resource "aws_s3_bucket" "public_bucket" {
  bucket = "my-public-bucket"
  acl    = "public-read"  # ⚠️ DANGEROUS: Public read access
  
  tags = {
    Name        = "Public Bucket"
    Environment = "Test"
  }
}

# MISCONFIGURATION 2: Security group with SSH open to the world
resource "aws_security_group" "open_ssh" {
  name        = "allow_ssh_from_anywhere"
  description = "Allow SSH from anywhere"
  
  ingress {
    description = "SSH from anywhere"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]  # ⚠️ DANGEROUS: Open to internet
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

# MISCONFIGURATION 3: RDS instance publicly accessible
resource "aws_db_instance" "public_db" {
  identifier           = "mydb"
  engine               = "mysql"
  engine_version       = "5.7"
  instance_class       = "db.t2.micro"
  allocated_storage    = 20
  username             = "admin"
  password             = "password123"  # ⚠️ DANGEROUS: Hardcoded password
  publicly_accessible  = true           # ⚠️ DANGEROUS: Publicly accessible
  skip_final_snapshot  = true
  
  tags = {
    Name = "Public Database"
  }
}

# MISCONFIGURATION 4: IAM policy with wildcard permissions
resource "aws_iam_policy" "overly_permissive" {
  name        = "overly-permissive-policy"
  description = "Policy with wildcard permissions"
  
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = "*"              # ⚠️ DANGEROUS: Allows all actions
        Resource = "*"              # ⚠️ DANGEROUS: On all resources
      }
    ]
  })
}

# MISCONFIGURATION 5: EC2 instance without encryption
resource "aws_instance" "unencrypted_instance" {
  ami           = "ami-0c55b159cbfafe1f0"
  instance_class = "t2.micro"
  
  # No encryption specified for root volume
  
  tags = {
    Name = "Unencrypted Instance"
  }
}

# SECURE EXAMPLE: Properly configured S3 bucket
resource "aws_s3_bucket" "secure_bucket" {
  bucket = "my-secure-bucket"
  acl    = "private"  # ✅ SECURE: Private access
  
  versioning {
    enabled = true
  }
  
  server_side_encryption_configuration {
    rule {
      apply_server_side_encryption_by_default {
        sse_algorithm = "AES256"
      }
    }
  }
  
  tags = {
    Name        = "Secure Bucket"
    Environment = "Production"
  }
}

# SECURE EXAMPLE: Properly configured security group
resource "aws_security_group" "secure_ssh" {
  name        = "allow_ssh_from_vpn"
  description = "Allow SSH only from VPN"
  
  ingress {
    description = "SSH from VPN"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/8"]  # ✅ SECURE: Only internal network
  }
  
  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
