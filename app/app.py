import os
import random
import time

from flask import Flask, Response, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

ERROR_RATE = float(os.getenv("ERROR_RATE", "0.0"))

# Métricas que o Prometheus vai coletar
REQUESTS = Counter("http_requests_total", "Total de requisicoes", ["path", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Tempo de resposta", ["path"])


@app.before_request
def start_timer():
    request.start_time = time.time()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        LATENCY.labels(request.path).observe(time.time() - request.start_time)
        REQUESTS.labels(request.path, str(response.status_code)).inc()
    return response


@app.route("/")
def home():
    time.sleep(random.uniform(0.01, 0.3))  # simula tempo de processamento
    if random.random() < ERROR_RATE:             # 10% das vezes dá erro de propósito
        return "Erro simulado", 500
    return "Ola! O site esta funcionando."


@app.route("/health")
def health():
    return "ok"


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)