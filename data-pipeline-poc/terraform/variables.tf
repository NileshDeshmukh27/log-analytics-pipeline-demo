variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "data-pipeline-poc"
}

variable "glue_worker_count" {
  description = "Number of Glue workers (DPUs)"
  type        = number
  default     = 2
}

# --- Mandatory Tags ---

variable "tag_project" {
  description = "Mandatory tag: project name"
  type        = string
  default     = "ai-innovation-lab-teamx"
}

variable "tag_owner" {
  description = "Mandatory tag: resource owner email"
  type        = string
  default     = "dnilesh@intraedge.com"
}

variable "tag_env" {
  description = "Mandatory tag: environment"
  type        = string
  default     = "sandbox"
}

variable "tag_client" {
  description = "Mandatory tag: client name"
  type        = string
  default     = "intraedge"
}

variable "tag_retain" {
  description = "Mandatory tag: whether to retain resources (true/false)"
  type        = string
  default     = "false"

  validation {
    condition     = contains(["true", "false"], var.tag_retain)
    error_message = "The retain tag must be either 'true' or 'false'."
  }
}
