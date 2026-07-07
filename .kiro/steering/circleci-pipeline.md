---
inclusion: always
---

# CircleCI Pipeline Generation Rules

Rules governing how AI agents generate or modify CircleCI pipeline configurations and related project files. These prevent deployment failures caused by common generation mistakes.

---

## Global npm installs require sudo

**Always use `sudo` for global npm installs in CircleCI.**

CircleCI's `cimg/*` Docker images run as a non-root user. Global npm installs without `sudo` fail with `EACCES` permission errors.

```yaml
# ✅ CORRECT
- run:
    name: Install AWS CDK CLI
    command: sudo npm install -g aws-cdk

# ❌ WRONG — fails with EACCES on cimg/* images
- run:
    name: Install AWS CDK CLI
    command: npm install -g aws-cdk
```

---

## Create all referenced files in the same commit

**When generating a pipeline config, always create all files the pipeline references in the same commit.** A pipeline that references `pyproject.toml`, `tests/`, `infrastructure/cdk.json`, or `infrastructure/app.py` will fail immediately if those files don't exist.

Minimum file set for a Python CDK project:

```
pyproject.toml
tests/__init__.py
tests/test_placeholder.py
infrastructure/app.py
infrastructure/cdk.json
infrastructure/stacks/__init__.py
infrastructure/stacks/app_stack.py
infrastructure/requirements.txt
```

**Never present a pipeline config as "done" without confirming every referenced file exists in the repo.**

---

## CDK synth and deploy: do not use --all for single-stack apps

**Use `cdk synth` without `--all` unless the CDK app explicitly defines multiple stacks.**

- `cdk synth` — synthesizes the default/only stack (correct for single-stack apps)
- `cdk synth --all` — attempts to synthesize all stacks; fails or produces unexpected behavior if only one stack exists

Same rule applies to `cdk deploy`:

```yaml
# ✅ CORRECT — single-stack app (the common case)
cdk synth --ci --quiet
cdk deploy --require-approval never --ci --app cdk.out

# ✅ CORRECT — multi-stack app (only when explicitly defined)
cdk synth --all --ci --quiet
cdk deploy --all --require-approval never --ci --app cdk.out

# ❌ WRONG — using --all on a single-stack app
cdk synth --all --ci --quiet   # may fail or produce warnings
```

---

## Never leave placeholder values in executable commands

**Never output commands containing `<YOUR_ACCOUNT_ID>`, `<ORG_ID>`, or similar angle-bracket placeholders as copyable/executable.**

If a value is needed:

1. Show how to retrieve it programmatically first
2. Then use the retrieved value in the subsequent command

```bash
# ✅ CORRECT — two-step: retrieve then use
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query 'Account' --output text)
echo "Using account: $AWS_ACCOUNT_ID"
# Now use $AWS_ACCOUNT_ID in the trust policy

# ❌ WRONG — placeholder that will literally fail if copy-pasted
aws iam create-role --assume-role-policy-document '{"Principal":{"Federated":"arn:aws:iam::<YOUR_ACCOUNT_ID>:oidc-provider/..."}}'
```

---

## Always validate CircleCI config before presenting as done

**Run `circleci config validate` (or use the CircleCI MCP config_helper tool) on any generated `.circleci/config.yml` before declaring the task complete.**

If validation fails, fix the errors before presenting the config to the user.

---

## Format Python with black before committing

**All Python files generated alongside the pipeline (app.py, stacks/, tests/) must be formatted with `black` (line length 88) before committing.**

This prevents the pipeline's own `black --check` lint step from failing on the first run.

---

## Pipeline prerequisite files checklist

Before presenting any CircleCI pipeline configuration as complete, verify ALL of the following files exist (or are being created in the same commit):

- [ ] `pyproject.toml` — Python dependencies + project metadata (with `[project.optional-dependencies.dev]` section)
- [ ] `tests/` directory with at least one test file
- [ ] `infrastructure/cdk.json` — CDK app configuration (CDK projects only)
- [ ] `infrastructure/app.py` — CDK app entry point (CDK projects only)
- [ ] `infrastructure/requirements.txt` — CDK-specific deps for `cdk synth` (CDK projects only)
- [ ] `.circleci/config.yml` — The pipeline config itself
