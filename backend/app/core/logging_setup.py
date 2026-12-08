import logging
from .config import settings


class RedactFilter(logging.Filter):
    def filter(self, record):
        msg = record.getMessage()
        for secret in (settings.xai_api_key, settings.el_api_key, settings.app_token):
            if secret:
                msg = msg.replace(secret, "***")
        record.msg = msg
        record.args = ()
        return True


def setup_logging():
    logging.basicConfig(
        level=getattr(logging, settings.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    for h in logging.getLogger().handlers:
        h.addFilter(RedactFilter())
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
