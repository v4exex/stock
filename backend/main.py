from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import logging
import time

from routers import alerts, auth, chart, disclosures, investors, jobs, market, position, stocks

app = FastAPI()
logger = logging.getLogger('uvicorn.error')

# 요청마다 주소 · 상태 · 걸린 시간을 한 줄로
@app.middleware('http')
async def log_requests(request: Request, call_next):
  start = time.perf_counter()
  response = await call_next(request)
  ms = (time.perf_counter() - start) * 1000
  logger.info(f'{request.method} {request.url.path} {response.status_code} {ms:.1f}ms')
  return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173'],
    allow_headers=['Authorization', 'Content-Type'],
    allow_credentials=True,
    allow_methods=['*'],
)

@app.get('/api/health')
def health():
  return {'status': 'ok'}

app.include_router(alerts.router)
app.include_router(auth.router)
app.include_router(chart.router)
app.include_router(disclosures.router)
app.include_router(investors.router)
app.include_router(jobs.router)
app.include_router(market.router)
app.include_router(position.router)
app.include_router(stocks.router)
