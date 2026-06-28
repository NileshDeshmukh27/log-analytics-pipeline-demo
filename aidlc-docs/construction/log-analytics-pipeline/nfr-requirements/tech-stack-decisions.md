# Tech Stack Decisions — log-analytics-pipeline

## Language & Runtime

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Language | Python 3.11+ | Per project-config, Glue native support |
| Package Manager | pip with pyproject.toml | Modern Python standard, PEP 621 |
| Virtual Environment | venv (standard library) | No extra tooling required |

## Infrastructure as Code

| Decision | Choice | Rationale |
|----------|--------|-----------|
| IaC Framework | AWS CDK v2 (Python) | Per project-config, IaC power available |
| CDK Library | `aws-cdk-lib` | Single package for all AWS constructs |
| Construct Level | L2 (curated) | Secure defaults, less boilerplate |

## Data Processing

| Decision | Choice | Rationale |
|----------|--------|-----------|
| ETL Engine | AWS Glue (PySpark) | Data Engineering power, managed service |
| Glue Version | 4.0 | Latest stable, Python 3.10 runtime |
| Worker Type | G.1X | Sufficient for demo-scale log processing |
| Number of Workers | 2 | Minimum for demo |
| Output Format | Parquet (snappy) | Columnar, efficient, standard |

## Testing

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Test Framework | pytest | Python standard, CDK assertions compatible |
| PBT Library | hypothesis | Python standard for property-based testing (TEST-02) |
| CDK Assertions | `aws_cdk.assertions` | Built-in CDK test utilities |
| Mocking | unittest.mock | Standard library, no extra dependency |

## Linting & Formatting

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Linter/Formatter | ruff | Fast, replaces flake8+isort+black |
| Type Checking | mypy (optional) | Type hints enforced by convention |

## Dependencies (Pinned — SEC-07)

```toml
[project]
requires-python = ">=3.11"

[project.dependencies]
aws-cdk-lib = "2.150.0"
constructs = "10.3.0"

[project.optional-dependencies]
dev = [
    "pytest==8.2.0",
    "hypothesis==6.100.0",
    "ruff==0.4.4",
    "boto3-stubs[glue,s3]==1.34.100",
]

glue = [
    "pyspark==3.5.1",
]
```

## Project Structure Decision

```
kiro-demo-10062026/
├── infra/                    # CDK infrastructure code
│   ├── __init__.py
│   ├── app.py               # CDK app entry point
│   └── log_analytics_stack.py  # Single CDK stack
├── glue_scripts/             # Glue ETL job scripts
│   ├── __init__.py
│   └── etl_transform.py     # PySpark transformation script
├── tests/                    # All tests
│   ├── __init__.py
│   ├── test_stack.py         # CDK assertion tests
│   ├── test_etl_logic.py    # Unit tests for ETL functions
│   └── test_etl_properties.py  # Property-based tests (Hypothesis)
├── pyproject.toml            # Project metadata and dependencies
├── cdk.json                  # CDK configuration
└── .gitignore                # Git ignore rules
```

## Key Design Decisions

| # | Decision | Alternatives Considered | Why This Choice |
|---|----------|------------------------|-----------------|
| 1 | Single CDK stack | Multiple stacks | User chose simplicity (Q3: A) |
| 2 | PySpark for ETL | Python shell job | PySpark scales, standard for Glue |
| 3 | Hypothesis for PBT | No PBT | Extension TEST active, user opted in |
| 4 | ruff over black+flake8 | black + flake8 + isort | Single tool, faster, modern |
| 5 | pyproject.toml over setup.py | setup.py + requirements.txt | Modern Python standard |
| 6 | Separate glue_scripts/ dir | Inline in infra/ | Clear separation of concerns |
