# --- Step Functions State Machine ---

resource "aws_sns_topic" "pipeline_notifications" {
  name = "${var.project_name}-notifications-${var.environment}"
  tags = local.mandatory_tags
}

resource "aws_sfn_state_machine" "data_pipeline" {
  name     = "${var.project_name}-pipeline-${var.environment}"
  role_arn = aws_iam_role.step_functions_role.arn
  tags     = local.mandatory_tags

  definition = jsonencode({
    Comment = "Data Pipeline: Landing → Bronze → Silver → Gold"
    StartAt = "BronzeIngestion"
    States = {
      BronzeIngestion = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"
        Parameters = {
          JobName = aws_glue_job.bronze_ingestion.name
        }
        ResultPath = "$.BronzeResult"
        Next       = "SilverTransform"
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "PipelineFailed"
          ResultPath  = "$.Error"
        }]
        Retry = [{
          ErrorEquals     = ["States.TaskFailed"]
          IntervalSeconds = 60
          MaxAttempts     = 2
          BackoffRate     = 2.0
        }]
      }
      SilverTransform = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"
        Parameters = {
          JobName = aws_glue_job.silver_transform.name
        }
        ResultPath = "$.SilverResult"
        Next       = "GoldAggregate"
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "PipelineFailed"
          ResultPath  = "$.Error"
        }]
        Retry = [{
          ErrorEquals     = ["States.TaskFailed"]
          IntervalSeconds = 60
          MaxAttempts     = 2
          BackoffRate     = 2.0
        }]
      }
      GoldAggregate = {
        Type     = "Task"
        Resource = "arn:aws:states:::glue:startJobRun.sync"
        Parameters = {
          JobName = aws_glue_job.gold_aggregate.name
        }
        ResultPath = "$.GoldResult"
        Next       = "PipelineSucceeded"
        Catch = [{
          ErrorEquals = ["States.ALL"]
          Next        = "PipelineFailed"
          ResultPath  = "$.Error"
        }]
        Retry = [{
          ErrorEquals     = ["States.TaskFailed"]
          IntervalSeconds = 60
          MaxAttempts     = 2
          BackoffRate     = 2.0
        }]
      }
      PipelineSucceeded = {
        Type     = "Task"
        Resource = "arn:aws:states:::sns:publish"
        Parameters = {
          TopicArn = aws_sns_topic.pipeline_notifications.arn
          Message  = "Data pipeline completed successfully."
          Subject  = "Pipeline Success: ${var.project_name}"
        }
        End = true
      }
      PipelineFailed = {
        Type     = "Task"
        Resource = "arn:aws:states:::sns:publish"
        Parameters = {
          TopicArn    = aws_sns_topic.pipeline_notifications.arn
          "Message.$" = "States.Format('Pipeline failed: {}', $.Error)"
          Subject     = "Pipeline FAILED: ${var.project_name}"
        }
        Next = "FailState"
      }
      FailState = {
        Type  = "Fail"
        Error = "PipelineExecutionFailed"
        Cause = "One or more Glue jobs failed. Check CloudWatch logs."
      }
    }
  })
}
