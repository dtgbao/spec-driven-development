# Cloud resources

The files describe the rights, the networks and the stores. An error here opens the data with no error in the app.

## Name each action and each resource of a role

A role with a star can do everything. A weakness in the app then becomes a weakness of the full account.

**Incorrect (each action on each resource):**

```hcl
data "aws_iam_policy_document" "app" {
  statement {
    actions   = ["*"]
    resources = ["*"]
  }
}
```

**Correct (two actions on one folder):**

```hcl
data "aws_iam_policy_document" "app" {
  statement {
    actions   = ["s3:GetObject", "s3:PutObject"]
    resources = ["arn:aws:s3:::example-app-uploads/invoices/*"]
  }
}
```

Start with nothing. Add the action that the error message names. The role of the app, the role of the pipeline and the role of a person are three roles.

**Prove it:** the cloud has a simulator for rights. The app can read one file of the folder, and it cannot list the other stores.

Reference: [AWS: Security best practices in IAM](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)

## Open only the public door

Programs search the full internet for open databases and admin ports, all day.

**Incorrect (the database is open to all):**

```hcl
resource "aws_vpc_security_group_ingress_rule" "database" {
  security_group_id = aws_security_group.database.id
  description       = "Postgres"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 5432
  to_port           = 5432
}
```

**Correct (only the app reaches the database):**

```hcl
resource "aws_vpc_security_group_ingress_rule" "database" {
  security_group_id            = aws_security_group.database.id
  description                  = "Postgres from the app"
  referenced_security_group_id = aws_security_group.app.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}
```

Only the load balancer has an open port, and it is 443. For the work of an admin, use the session tool of the cloud with a login, and no open port 22 or 3389.

**Prove it:** `nc -zv -w 5 <address of the database> 5432` from a computer outside fails.

Reference: [AWS: Security group rules](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html)

## Close and encrypt each store

A store or a backup that a person opens "for a test" stays open. Write the closed state into the file, so that the next run corrects it.

**Incorrect (public, not encrypted, and gone after one wrong command):**

```hcl
resource "aws_db_instance" "main" {
  identifier          = "example-app"
  engine              = "postgres"
  instance_class      = "db.t4g.micro"
  allocated_storage   = 20
  username            = "app"
  password            = "change-me"
  publicly_accessible = true
  skip_final_snapshot = true
}
```

**Correct (inside, encrypted, and the cloud keeps the password):**

```hcl
resource "aws_db_instance" "main" {
  identifier                  = "example-app"
  engine                      = "postgres"
  instance_class              = "db.t4g.micro"
  allocated_storage           = 20
  username                    = "app"
  manage_master_user_password = true
  publicly_accessible         = false
  storage_encrypted           = true
  backup_retention_period     = 7
  deletion_protection         = true
  final_snapshot_identifier   = "example-app-final"
}
```

For files, block all public access of the account and give signed links. Accept only TLS 1.2 or later. `storage_encrypted` on a database that exists makes a new database: plan the move first.

**Prove it:** the plan shows no `publicly_accessible = true`. A connection with no TLS fails.

Reference: [AWS: Encrypting Amazon RDS resources](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Overview.Encryption.html)

## Also

- The state file of Terraform has passwords in plain text. Keep it in an encrypted store with a lock, never in Git.
- A person reads the plan before it runs. A line with `destroy` or `replace` needs a clear yes.
- The pipeline changes the production, not a person in the console. Then each change has a review and a record.
- On a server of AWS, demand version 2 of the metadata service: `http_tokens = "required"`.
- Turn on the record of all actions of the account. Send it to an account that the app team cannot change.
- Production and test are two accounts or two projects.
