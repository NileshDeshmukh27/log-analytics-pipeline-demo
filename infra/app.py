"""CDK application entry point for the log analytics pipeline."""

import aws_cdk as cdk

from infra.log_analytics_stack import LogAnalyticsStack

app = cdk.App()
LogAnalyticsStack(app, "LogAnalyticsStack")
app.synth()
