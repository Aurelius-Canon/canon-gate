# This package is the intended location for pluggable execution adapters.
#
# Each adapter should handle the logic for a specific type of egress, such as:
# - A mock executor for testing.
# - A Python function executor.
# - An HTTP callback executor to trigger external microservices.
# - A message queue executor (e.g., RabbitMQ, SQS) for asynchronous tasks.
