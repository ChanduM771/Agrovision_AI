"""FastAPI entrypoint — 'FastAPI receives request (predict/compare)'
in the diagram. Routes live in routers/; this file just wires them
together. See docs/06_Architecture.md and docs/05_API_Contract.md.
"""
from fastapi import FastAPI

from routers import predict, compare, health

app = FastAPI(title="AgroVision Vision Model API")

app.include_router(predict.router)
app.include_router(compare.router)
app.include_router(health.router)
