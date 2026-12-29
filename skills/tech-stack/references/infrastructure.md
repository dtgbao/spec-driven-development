# Stack: infrastructure

Checked: 2026-12-29

These needs come after the first need for a server. An app with one host and no cloud resource needs no tool of the first two rows.

| Need | Options, most used first |
|---|---|
| Cloud resources as files | **Terraform** (each cloud, Business Source License) · OpenTofu (the same files, open source) · Pulumi (TypeScript, Python, Go, .NET, Java) |
| Cloud resources declared with the code of the app | SST (one TypeScript file, many providers) · **Encore** (TypeScript, Go, Python, Rust; AWS and Google Cloud) · Nitric (TypeScript, Python, Go, Dart; AWS, Google Cloud and Azure) |
| CI/CD | **GitHub Actions** · GitLab CI · Jenkins (a server that your team runs) |
| Load test | **k6** (JavaScript files, one program) · Locust (Python files) · JMeter (many protocols, a desktop editor) |

- Use the CI/CD of the host that has the repository. A second one needs a reason.
- The second row is only for a team whose languages and clouds are in the note of the option. Terraform stays the default for the rest.
- The free part of Encore creates no cloud resource: it builds a Docker image and a settings file. Its paid platform creates them. Prices of 2026-12: 49 USD for each member, 99 USD for each environment and 2.50 USD for each resource, each month. Read its price page again.
- A team that uses one cloud can already have the tool of that cloud, such as AWS CDK or CloudFormation. Then that tool wins.
