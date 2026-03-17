import multiprocessing
import os


bind = "0.0.0.0:8000"
workers = max(2, multiprocessing.cpu_count() // 2)
threads = int(os.getenv("GUNICORN_THREADS", "4"))
timeout = int(os.getenv("GUNICORN_TIMEOUT", "60"))
graceful_timeout = 30
accesslog = "-"
errorlog = "-"
loglevel = os.getenv("NEMA_LOG_LEVEL", "info").lower()

