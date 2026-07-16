output "state_machine_arn" {
  value = aws_sfn_state_machine.loan_orchestration.arn
}

output "state_machine_name" {
  value = aws_sfn_state_machine.loan_orchestration.name
}

output "decisions_topic_arn" {
  value = aws_sns_topic.decisions.arn
}

output "agent_invoker_function_name" {
  value = aws_lambda_function.agent_invoker.function_name
}
