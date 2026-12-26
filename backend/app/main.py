import logging
import time
from uuid import uuid4
from fastapi import FastAPI, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from . import auth_routes, document_routes, chat_routes, analytics_routes
from .logging_config import configure_logging, log_event

configure_logging()

app=FastAPI(title='Enterprise AI Knowledge Assistant',version='1.0.0',docs_url='/api/docs',openapi_url='/api/openapi.json',redoc_url=None)
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings().cors_origins.split(',') if x.strip()],allow_methods=['GET','POST','PATCH','DELETE','OPTIONS'],allow_headers=['Authorization','Content-Type'],allow_credentials=False)
for router in (auth_routes.router,document_routes.router,chat_routes.router,analytics_routes.router): app.include_router(router,prefix='/api')


@app.middleware('http')
async def security_headers(request: Request,call_next):
    started=time.perf_counter(); request_id=str(uuid4())
    # Reverse proxy is also configured to cap uploads, including chunked bodies.
    length=request.headers.get('content-length')
    if length and length.isdigit() and int(length)>(settings().max_upload_mb*1024*1024+1024*1024):
        return JSONResponse(status_code=413,content={'detail':'Request body exceeds size limit'})
    response=await call_next(request)
    response.headers['X-Request-ID']=request_id
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Cache-Control']='no-store'
    log_event('request_completed',method=request.method,route=getattr(request.scope.get('route'),'path','unmatched'),status=response.status_code,duration_ms=round((time.perf_counter()-started)*1000,2),request_id=request_id)
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request,exc):
    return JSONResponse(status_code=422,content={'detail':'Invalid request','errors':[{'location':list(e['loc']),'message':e['msg']} for e in exc.errors()]})


@app.exception_handler(Exception)
async def safe_error(request,exc):
    log_event('unhandled_request_error',level=logging.ERROR,error_type=type(exc).__name__)
    return JSONResponse(status_code=500,content={'detail':'Unexpected server error'})


@app.get('/api/health',tags=['operations'])
def health(db: Session=Depends(get_db)):
    try: db.execute(text('SELECT 1')); return {'status':'ok'}
    except Exception: return JSONResponse(status_code=503,content={'status':'unavailable'})
