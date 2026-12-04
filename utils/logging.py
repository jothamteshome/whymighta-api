import logging

class HealthCheckFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        log_message = record.getMessage()
        return "/health" not in log_message
