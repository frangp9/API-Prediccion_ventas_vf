from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


OUT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = OUT_DIR.parent


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_width(cell, width_dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.first_child_found_in("w:tcW")
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(width_dxa))
    tc_w.set(qn("w:type"), "dxa")


def configure_doc(title, subtitle):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    styles = doc.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"].font.size = Pt(11)
    styles["Normal"].paragraph_format.space_after = Pt(6)
    styles["Normal"].paragraph_format.line_spacing = 1.25

    for style_name, size, color in [
        ("Heading 1", 16, "2E74B5"),
        ("Heading 2", 13, "2E74B5"),
        ("Heading 3", 12, "1F4D78"),
    ]:
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = title_p.add_run(title)
    run.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor.from_string("0B2545")

    subtitle_p = doc.add_paragraph()
    subtitle_run = subtitle_p.add_run(subtitle)
    subtitle_run.font.size = Pt(11)
    subtitle_run.font.color.rgb = RGBColor.from_string("555555")

    return doc


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Inches(0.375)
        p.paragraph_format.first_line_indent = Inches(-0.188)
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.left_indent = Inches(0.375)
        p.paragraph_format.first_line_indent = Inches(-0.188)
        p.add_run(item)


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, header in enumerate(headers):
        hdr[i].text = header
        set_cell_shading(hdr[i], "E8EEF5")
        hdr[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        if widths:
            set_cell_width(hdr[i], widths[i])

    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if widths:
                set_cell_width(cells[i], widths[i])
    doc.add_paragraph()


def build_steps_doc():
    doc = configure_doc(
        "Guia paso a paso - Plataforma de Inteligencia Comercial Predictiva",
        "Creacion, configuracion, ejecucion y despliegue Docker de la aplicacion LSTM.",
    )

    doc.add_heading("1. Objetivo", level=1)
    doc.add_paragraph(
        "Esta guia explica como crear la estructura del proyecto, copiar los artefactos del modelo, "
        "instalar dependencias, levantar la aplicacion con Docker y validar Swagger y Dash."
    )

    doc.add_heading("2. Estructura requerida", level=1)
    add_table(
        doc,
        ["Ruta", "Proposito"],
        [
            ["app/", "Configuracion, logging y excepciones de dominio."],
            ["api/", "Schemas Pydantic y rutas REST FastAPI."],
            ["dashboard/", "Plotly Dash: layout, callbacks y graficos."],
            ["services/", "Carga de modelos por categoria, preprocesamiento, prediccion y analitica."],
            ["models/exported_models/", "Carpetas Gel, Inyectables y Tabletas con model.keras, scaler.pkl y config.json."],
            ["data/", "Dataset historico para dashboard y pruebas."],
        ],
        [2200, 7160],
    )

    doc.add_heading("3. Pasos de creacion", level=1)
    add_numbered(
        doc,
        [
            "Crear la carpeta Proyecto y las subcarpetas app, api, dashboard, services, models, data, static, templates y docs.",
            "Ejecutar la ultima celda del notebook 3_RNN_LSTM_Prediccion_Ventas_ (1).ipynb para generar exported_models/.",
            "Copiar exported_models/Gel/model.keras, scaler.pkl y config.json dentro de models/exported_models/Gel/.",
            "Copiar exported_models/Inyectables/model.keras, scaler.pkl y config.json dentro de models/exported_models/Inyectables/.",
            "Copiar exported_models/Tabletas/model.keras, scaler.pkl y config.json dentro de models/exported_models/Tabletas/.",
            "Copiar exported_models/metrics_summary.csv dentro de models/exported_models/.",
            "Copiar ventas_transacciones_diarias_v2.csv dentro de data/.",
            "Crear los modulos Python respetando separacion entre API, dashboard y servicios.",
            "Crear requirements.txt, Dockerfile, docker-compose.yml y .env.",
            "Validar sintaxis Python y configuracion Docker Compose.",
            "Ejecutar docker compose up --build.",
            "Abrir Swagger en http://localhost:8000/docs y Dash en http://localhost:8000/dashboard/.",
        ],
    )

    doc.add_heading("4. Comandos principales", level=1)
    add_table(
        doc,
        ["Comando", "Uso"],
        [
            ["docker compose up --build", "Construye la imagen y levanta la aplicacion."],
            ["docker compose down", "Detiene y elimina los contenedores del proyecto."],
            ["uvicorn main:app --reload", "Ejecucion local durante desarrollo."],
            ["GET /health", "Verifica que el modelo este cargado."],
            ["POST /predict", "Predice ventas futuras para una categoria."],
        ],
        [3600, 5760],
    )

    doc.add_heading("5. Validacion funcional", level=1)
    add_bullets(
        doc,
        [
            "Swagger debe mostrar GET /, GET /health, POST /predict y POST /predict-multiple.",
            "GET /health debe devolver model_loaded igual a true y listar Gel, Inyectables y Tabletas.",
            "El dashboard debe mostrar KPIs, graficos Plotly y tabla exportable a Excel.",
            "El endpoint /predict debe recibir al menos window_size meses de historial segun el config.json de la categoria.",
        ],
    )

    output = OUT_DIR / "Guia_Paso_a_Paso_Despliegue_LSTM_Modelos_Por_Categoria.docx"
    doc.save(output)
    return output


def build_code_detail_doc():
    doc = configure_doc(
        "Detalle tecnico del codigo - Plataforma LSTM",
        "Explicacion por archivo: que hace, por que existe y como se relaciona con la arquitectura.",
    )

    doc.add_heading("1. Vision de arquitectura", level=1)
    doc.add_paragraph(
        "La solucion separa presentacion, API y logica de negocio. FastAPI expone contratos REST, "
        "Dash consume servicios internos para visualizacion y services contiene todo el flujo de ML."
    )

    doc.add_heading("2. Responsabilidad por archivo", level=1)
    add_table(
        doc,
        ["Archivo", "Responsabilidad"],
        [
            ["main.py", "Crea FastAPI, configura CORS, carga servicios y monta Dash en /dashboard/."],
            ["app/config.py", "Centraliza variables de entorno y rutas configurables."],
            ["app/logging_config.py", "Define formato y nivel de logging profesional."],
            ["app/exceptions.py", "Declara errores de dominio para modelo, validacion y prediccion."],
            ["api/schemas.py", "Define contratos Pydantic visibles en Swagger."],
            ["api/routes.py", "Implementa endpoints REST sin logica ML interna."],
            ["services/model_loader.py", "Carga un model.keras, scaler.pkl y config.json por categoria una sola vez."],
            ["services/preprocessing.py", "Transforma historial mensual a features segun columnas_usadas del config.json."],
            ["services/predictor.py", "Selecciona el modelo de la categoria y orquesta prepare_input, predict, predict_future e inverse_scaling."],
            ["services/analytics.py", "Genera detalles EDA: tendencia mensual, resumen por categoria, medidas numericas y metricas."],
            ["dashboard/layouts.py", "Define UI oscura, controles, graficos y tabla."],
            ["dashboard/callbacks.py", "Actualiza KPIs, graficos, tabla y exportacion Excel."],
            ["dashboard/dashboard.py", "Crea la app Dash y registra callbacks."],
        ],
        [2700, 6660],
    )

    doc.add_heading("3. Flujo de prediccion", level=1)
    add_numbered(
        doc,
        [
            "El cliente envia categoria, meses e historial a POST /predict.",
            "FastAPI valida el JSON con Pydantic.",
            "routes.py llama a Predictor sin conocer detalles de TensorFlow.",
            "Predictor selecciona los artefactos de la categoria: model.keras, scaler.pkl y config.json.",
            "Predictor solicita a preprocessing.py limpiar fechas, ventas y categoria.",
            "El scaler de esa categoria transforma Venta a Venta_scaled.",
            "Se construye una ventana de window_size meses con columnas_usadas en el orden exportado.",
            "El modelo Keras de esa categoria predice el siguiente mes.",
            "La prediccion escalada se inserta en la ventana para predecir meses posteriores.",
            "inverse_scaling devuelve ventas proyectadas en unidades reales.",
            "FastAPI devuelve JSON limpio y documentado en Swagger.",
        ],
    )

    doc.add_heading("4. Buenas practicas aplicadas", level=1)
    add_bullets(
        doc,
        [
            "SOLID: cada modulo tiene una responsabilidad clara.",
            "Clean Code: nombres descriptivos, type hints y docstrings.",
            "Carga unica del modelo: evita costo de carga por peticion.",
            "Configuracion por entorno: rutas y parametros no estan quemados en codigo.",
            "Manejo de errores: errores de dominio convertidos a respuestas HTTP limpias.",
            "Dashboard desacoplado: Dash reutiliza Predictor y AnalyticsService.",
        ],
    )

    doc.add_heading("5. Puntos de extension", level=1)
    add_table(
        doc,
        ["Necesidad futura", "Donde modificar"],
        [
            ["Nuevo modelo", "Agregar una carpeta nueva en models/exported_models y mantener model.keras, scaler.pkl, config.json."],
            ["Nuevas features", "Actualizar services/preprocessing.py y columnas_usadas del config.json."],
            ["Nuevo grafico Dash", "dashboard/layouts.py y dashboard/callbacks.py."],
            ["Nuevo endpoint", "api/schemas.py y api/routes.py."],
            ["Nuevo origen de datos", "services/analytics.py o nuevo repositorio de datos."],
        ],
        [3000, 6360],
    )

    output = OUT_DIR / "Detalle_Codigo_Plataforma_LSTM_Modelos_Por_Categoria.docx"
    doc.save(output)
    return output


if __name__ == "__main__":
    print(build_steps_doc())
    print(build_code_detail_doc())
