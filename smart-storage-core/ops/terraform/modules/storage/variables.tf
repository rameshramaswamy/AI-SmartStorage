variable "redis_password" {
  type      = string
  sensitive = true
}

variable "minio_user" {
  type    = string
  default = "admin"
}

variable "minio_password" {
  type      = string
  sensitive = true
}

variable "postgres_password" {
  type      = string
  sensitive = true
}