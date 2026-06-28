# Build Instructions — log-analytics-pipeline

## Prerequisites

| Tool | Version | Installation |
|------|---------|-------------|
| Python | 3.11+ | `brew install python@3.11` or `pyenv install 3.11` |
| Node.js | 18+ | Required for AWS CDK CLI |
| AWS CDK CLI | 2.x | `npm install -g aws-cdk` |

## Setup Steps

### 1. Create Virtual Environment

```bash
cd kiro-demo-10062026
python3 -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows
```

### 2. Install Dependencies

```bash
pip install -e ".[dev]"
```

This installs:
- `aws-cdk-lib==2.150.0` — CDK constructs
- `constructs==10.3.0` — CDK base construct
- `pytest==8.2.0` — Test framework
- `hypothesis==6.100.0` — Property-based testing
- `ruff==0.4.4` — Linter/formatter

### 3. Verify Installation

```bash
python -c "import aws_cdk; print(f'CDK version: {aws_cdk.__version__}')"
pytest --version
cdk --version
```

## Build (CDK Synth)

```bash
cdk synth
```

**Expected output**: CloudFormation template in `cdk.out/LogAnalyticsStack.template.json`

**Validation**: The template should contain 16 resources (2 S3 buckets, Glue DB, Crawler, ETL Job, 2 IAM roles, bucket policies, custom resources for auto-delete).

## Lint

```bash
ruff check .
ruff format --check .
```

## Full Build Command (one-liner)

```bash
source .venv/bin/activate && pip install -e ".[dev]" && ruff check . && pytest && cdk synth --quiet
```
