---
inclusion: always
---

# Python CDK Project Standards

Rules governing how AI agents generate and structure AWS CDK projects written in Python. These ensure consistency across COS projects and prevent common scaffolding mistakes.

---

## Code Formatting

**All Python code must pass `black` with default settings (line length 88).**

```python
# ✅ CORRECT — black-formatted multi-line function call
stack = AppStack(
    self,
    "CosDataStack",
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT"),
        region=os.getenv("CDK_DEFAULT_REGION"),
    ),
)

# ❌ WRONG — single-line cramming
stack = AppStack(self, "CosDataStack", env=cdk.Environment(account=os.getenv("CDK_DEFAULT_ACCOUNT"), region=os.getenv("CDK_DEFAULT_REGION")))
```

### Multi-line function calls

- One argument per line
- Trailing comma on the last argument
- Closing parenthesis on its own line, aligned with the opening statement

```python
# ✅ CORRECT
bucket = s3.Bucket(
    self,
    "DataBucket",
    bucket_name=f"cos-{project}-{env}-data",
    versioned=True,
    encryption=s3.BucketEncryption.S3_MANAGED,
    removal_policy=cdk.RemovalPolicy.RETAIN,
)

# ❌ WRONG — no trailing comma, closing paren not on own line
bucket = s3.Bucket(
    self, "DataBucket",
    bucket_name=f"cos-{project}-{env}-data",
    versioned=True,
    encryption=s3.BucketEncryption.S3_MANAGED,
    removal_policy=cdk.RemovalPolicy.RETAIN)
```

---

## Project Structure

**COS CDK projects use an `infrastructure/` subdirectory layout:**

```
project-root/
├── src/                          # Application code (Glue scripts, Lambda handlers)
├── tests/                        # Application tests + CDK assertion tests
│   ├── __init__.py
│   └── test_placeholder.py
├── infrastructure/               # CDK project lives here
│   ├── app.py                    # CDK app entry point
│   ├── cdk.json                  # CDK configuration (app command, context)
│   ├── stacks/
│   │   ├── __init__.py
│   │   └── app_stack.py          # Main stack definition
│   └── requirements.txt          # CDK-specific deps (aws-cdk-lib, constructs)
├── pyproject.toml                # Project metadata + all dependencies
└── .circleci/
    └── config.yml                # Pipeline configuration
```

---

## Scaffolding Rule: All Required Files Together

**When scaffolding a new CDK project, always create ALL required files in a single operation.** Never create a subset and leave others for later — the pipeline will fail on the first push if any file is missing.

The required files:

1. **`pyproject.toml`** — Project metadata + all dependencies (repo root)
2. **`infrastructure/app.py`** — CDK app entry point
3. **`infrastructure/cdk.json`** — CDK configuration
4. **`infrastructure/stacks/__init__.py`** — Package init
5. **`infrastructure/stacks/app_stack.py`** — Main stack class
6. **`infrastructure/requirements.txt`** — CDK-specific deps (aws-cdk-lib, constructs — used by `cdk synth`)
7. **`tests/__init__.py`** — Test package init (repo root)
8. **`tests/test_placeholder.py`** — At least one passing test (repo root)

---

## File Templates

### app.py (in infrastructure/)

```python
#!/usr/bin/env python3
"""CDK app entry point."""
import os

import aws_cdk as cdk

from stacks.app_stack import AppStack

app = cdk.App()

AppStack(
    app,
    "AppStack",
    env=cdk.Environment(
        account=os.getenv("CDK_DEFAULT_ACCOUNT"),
        region=os.getenv("CDK_DEFAULT_REGION", "us-east-1"),
    ),
)

app.synth()
```

### cdk.json (in infrastructure/)

```json
{
  "app": "python3 app.py",
  "watch": {
    "include": ["**"],
    "exclude": [
      "README.md",
      "cdk*.json",
      "requirements*.txt",
      "source.bat",
      "**/__pycache__",
      "tests"
    ]
  },
  "context": {
    "@aws-cdk/aws-lambda:recognizeLayerVersion": true,
    "@aws-cdk/core:checkSecretUsage": true,
    "@aws-cdk/core:enablePartitionLiterals": true
  }
}
```

### stacks/__init__.py (in infrastructure/stacks/)

```python
"""CDK stack definitions."""
```

### stacks/app_stack.py (in infrastructure/stacks/)

```python
"""Main application stack."""
from aws_cdk import Stack
from constructs import Construct


class AppStack(Stack):
    """Primary infrastructure stack."""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Add constructs here
```

### pyproject.toml (repo root)

```toml
[project]
name = "cos-data-pipeline"
version = "0.1.0"
description = "COS Data Pipeline — ETL and infrastructure"
requires-python = ">=3.11"
dependencies = [
    "aws-cdk-lib>=2.100.0",
    "constructs>=10.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "black>=23.0",
    "ruff>=0.1.0",
    "mypy>=1.0",
    "moto[all]>=4.0",
]

[tool.black]
line-length = 88

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "W"]

[tool.mypy]
python_version = "3.11"
ignore_missing_imports = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--cov=src --cov-report=term-missing"
```

### infrastructure/requirements.txt (CDK-specific — used by cdk synth)

```
aws-cdk-lib>=2.100.0
constructs>=10.0.0
```

### tests/__init__.py (repo root tests/)

```python
"""Test package."""
```

### tests/test_placeholder.py (repo root tests/)

```python
"""Placeholder test to ensure pytest finds the test directory."""
import aws_cdk as cdk
from aws_cdk.assertions import Template

from stacks.app_stack import AppStack


def test_stack_creates_successfully():
    """Verify the stack synthesizes without errors."""
    app = cdk.App()
    stack = AppStack(app, "TestStack")
    Template.from_stack(stack)
```

---

## CDK-Specific Rules

- **`cdk synth`** without `--all` for single-stack apps
- **`cdk deploy`** without `--all` for single-stack apps
- **Always use `--require-approval never`** in CI (the approval gate is CircleCI's job, not CDK's)
- **Always use `--ci`** flag for non-interactive mode
- **Never hardcode account IDs or regions** — use environment variables (`CDK_DEFAULT_ACCOUNT`, `CDK_DEFAULT_REGION`)
- **Default region is `us-east-1`** for all COS projects
- **Use `sudo npm install -g aws-cdk`** in CircleCI (cimg/* images are non-root)
- **All CDK commands run from `infrastructure/` subdirectory** — always `cd infrastructure` before `cdk synth`/`cdk deploy`
- **Single AWS account** — dev and prod are isolated by stack naming, not by account separation
