# Inteligencia Comercial Predictiva LSTM

Aplicacion profesional para desplegar modelos LSTM entrenados en TensorFlow/Keras que predicen ventas mensuales futuras por categoria de producto.

La arquitectura sigue el ultimo notebook `3_RNN_LSTM_Prediccion_Ventas_ (1).ipynb`, donde se entrena un modelo independiente para cada categoria:

- `Gel`
- `Inyectables`
- `Tabletas`

## Arquitectura

```text
Proyecto/
├── app/                  # Configuracion, logging y excepciones
├── api/                  # Rutas FastAPI y schemas Pydantic
├── dashboard/            # Plotly Dash: layout, callbacks y graficos
├── services/             # Model loader, preprocessing, predictor y EDA
├── models/
│   └── exported_models/  # Artefactos por categoria exportados por el notebook
├── data/                 # Dataset de ventas para historico y EDA
├── main.py               # FastAPI + montaje Dash
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Artefactos del modelo

La aplicacion espera exactamente la estructura exportada por el notebook:

```text
models/exported_models/
├── Gel/
│   ├── model.keras
│   ├── scaler.pkl
│   └── config.json
├── Inyectables/
│   ├── model.keras
│   ├── scaler.pkl
│   └── config.json
├── Tabletas/
│   ├── model.keras
│   ├── scaler.pkl
│   └── config.json
└── metrics_summary.csv
```

Cada `config.json` debe incluir:

- `categoria`
- `window_size`
- `horizon`
- `unidad_prediccion`
- `modo_entrenamiento`
- `columnas_usadas`
- `metricas`

## Tecnologias

- Python 3.11
- TensorFlow / Keras
- FastAPI
- Uvicorn
- Plotly Dash
- Pandas
- Numpy
- Scikit-Learn
- Joblib
- Docker
- Docker Compose

## Instalacion local

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Docker

```bash
docker compose up --build
```

Servicios:

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health
- Dashboard: http://localhost:8000/dashboard/

## API REST

### GET /

Estado general del servidor.

### GET /health

Verifica que los modelos de `Gel`, `Inyectables` y `Tabletas` fueron cargados.

### POST /predict

Predice ventas futuras para una categoria.

```json
{
  "categoria": "Gel",
  "months": 6,
  "history": [
    {"fecha": "2025-12-01", "venta": 65000},
    {"fecha": "2026-01-01", "venta": 67000},
    {"fecha": "2026-02-01", "venta": 69000},
    {"fecha": "2026-03-01", "venta": 71000},
    {"fecha": "2026-04-01", "venta": 70000},
    {"fecha": "2026-05-01", "venta": 73000}
  ]
}
```

El historial debe contener al menos `window_size` meses, valor tomado desde el `config.json` de la categoria.

### POST /predict-multiple

Permite enviar varias categorias en una sola solicitud.

## Dashboard

El dashboard oscuro muestra:

- Detalles EDA del notebook: tendencia mensual, resumen por categoria y medidas de tendencia central.
- Grafico 1: historico vs prediccion futura.
- Grafico 2: comparacion de categorias en barras.
- Tabla interactiva de predicciones futuras.
- Exportacion de resultados a Excel.

## Variables de entorno

```env
APP_NAME=Inteligencia Comercial Predictiva
APP_VERSION=1.0.0
MODEL_BASE_DIR=models/exported_models
METRICS_PATH=models/exported_models/metrics_summary.csv
DATA_PATH=data/ventas_transacciones_diarias_v2.csv
DEFAULT_MONTHS=12
LOG_LEVEL=INFO
```

## Calidad de codigo

- Separacion entre API, dashboard y logica de negocio.
- Carga unica de modelos al iniciar la app.
- Type hints y docstrings.
- Logging centralizado.
- Pydantic para contratos.
- Manejo de excepciones HTTP.
- Configuracion por variables de entorno.
