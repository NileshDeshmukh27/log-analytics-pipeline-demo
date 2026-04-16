# Mandatory tags required by SCP at resource creation time.
# These are applied explicitly on every resource via `tags = local.mandatory_tags`
# in addition to the provider default_tags (belt and suspenders).

locals {
  mandatory_tags = {
    project   = var.tag_project
    owner     = var.tag_owner
    env       = var.tag_env
    client    = var.tag_client
    retain    = var.tag_retain
    ManagedBy = "terraform"
  }
}
