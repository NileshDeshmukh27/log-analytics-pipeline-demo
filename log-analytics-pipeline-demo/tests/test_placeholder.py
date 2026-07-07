"""Placeholder test to ensure pytest finds the test directory."""
import sys
from pathlib import Path

import aws_cdk as cdk
from aws_cdk.assertions import Template

# Add infrastructure/ to path so stacks module resolves
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "infrastructure"))

from stacks.app_stack import AppStack


def test_stack_creates_successfully():
    """Verify the stack synthesizes without errors."""
    app = cdk.App()
    stack = AppStack(app, "TestStack")
    Template.from_stack(stack)


def test_stack_has_glue_job():
    """Verify the stack includes a Glue ETL job."""
    app = cdk.App()
    stack = AppStack(app, "TestStack")
    template = Template.from_stack(stack)
    template.resource_count_is("AWS::Glue::Job", 1)


def test_stack_has_glue_crawler():
    """Verify the stack includes a Glue crawler."""
    app = cdk.App()
    stack = AppStack(app, "TestStack")
    template = Template.from_stack(stack)
    template.resource_count_is("AWS::Glue::Crawler", 1)
