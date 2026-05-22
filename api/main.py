from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.vector_database import init_db
from api.routes.overview import router as overview_router
from api.routes.stocks import router as stocks_router
from api.routes.alerts import router as alerts_router
from api.routes.sectors import router as sectors_router
from api.routes.research import router as research_router
from api.routes.portfolio import router as portfolio_router
from api.routes.history import router as history_router

init_db()

app = FastAPI(title='Obsidian Vector API', version='1.0.1')
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(overview_router)
app.include_router(stocks_router)
app.include_router(alerts_router)
app.include_router(sectors_router)
app.include_router(research_router)
app.include_router(portfolio_router)
app.include_router(history_router)

@app.get('/')
def root():
    return {'name': 'Obsidian Vector API', 'status': 'ok', 'docs': '/docs', 'version': '1.0.1'}

@app.get('/health')
def health():
    return {'status': 'ok', 'version': '1.0.1'}
