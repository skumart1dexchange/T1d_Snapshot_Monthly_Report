import logging
import sys

class ReportLogger:
    def __init__(self, name: str, level: str = "INFO"):
        self.logger = logging.getLogger(name)
        if not self.logger.handlers:  # Prevent duplicate handlers in ECS/Lambda
            self.logger.setLevel(getattr(logging, level.upper(), logging.INFO))
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)
            self.logger.propagate = False

    def get_logger(self):
        return self.logger