"""Log only allowlisted operational metadata; never raw prompts, headers or URLs."""
import json
import logging
from datetime import datetime, timezone

ALLOWED={'event','method','route','status','duration_ms','request_id','error_type','outcome'}


class OperationalFormatter(logging.Formatter):
    def format(self,record):
        fields=getattr(record,'safe_fields',{})
        return json.dumps({'timestamp':datetime.now(timezone.utc).isoformat(),'level':record.levelname,'component':record.name,**{k:v for k,v in fields.items() if k in ALLOWED}},ensure_ascii=False)


def configure_logging():
    logger=logging.getLogger('knowledgehq'); logger.setLevel(logging.INFO);logger.propagate=False
    if not logger.handlers:
        handler=logging.StreamHandler();handler.setFormatter(OperationalFormatter());logger.addHandler(handler)
    # Do not emit third-party transport debug logs that could contain request details.
    for name in ('openai','httpx','httpcore','botocore','boto3','sqlalchemy.engine'):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    for name in ('uvicorn.error','uvicorn.access'):
        server_logger=logging.getLogger(name);server_logger.handlers.clear();server_logger.propagate=False
        server_handler=logging.StreamHandler();server_handler.setFormatter(OperationalFormatter());server_logger.addHandler(server_handler)
        server_logger.setLevel(logging.ERROR)


def log_event(event,level=logging.INFO,**fields):
    logging.getLogger('knowledgehq').log(level,'operational_event',extra={'safe_fields':{'event':event,**fields}})
