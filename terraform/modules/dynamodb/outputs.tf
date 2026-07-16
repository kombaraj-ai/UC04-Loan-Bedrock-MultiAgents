output "loan_applications_table_name" {
  value = aws_dynamodb_table.loan_applications.name
}

output "loan_applications_table_arn" {
  value = aws_dynamodb_table.loan_applications.arn
}

output "audit_log_table_name" {
  value = aws_dynamodb_table.audit_log.name
}

output "audit_log_table_arn" {
  value = aws_dynamodb_table.audit_log.arn
}
