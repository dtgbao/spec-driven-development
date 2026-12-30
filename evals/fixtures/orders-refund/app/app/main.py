from fastapi import FastAPI

from app import logs
from app.orders.presentation.exception_handlers import add_order_exception_handlers
from app.orders.presentation.router import router
from app.shared.exception_handlers import add_shared_exception_handlers
from app.shared.request_log import request_log

logs.setup()
app = FastAPI()
app.middleware("http")(request_log)
add_shared_exception_handlers(app)
add_order_exception_handlers(app)
app.include_router(router)
