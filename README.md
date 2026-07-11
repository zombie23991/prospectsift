# Intake Lead Sniper

Herramienta interna para encontrar y priorizar leads para Intake.

La idea es sencilla: le das una lista de dominios, el sistema analiza sus webs, detecta senales de volumen y soporte, calcula un score, genera mensajes comerciales y te deja revisar todo desde una UI local.

## Que problema resuelve

Intake ayuda a empresas con muchas dudas o peticiones repetidas de usuarios a resolverlas mejor, sin que todo dependa de una persona del equipo.

Este proyecto ayuda a encontrar empresas donde puede haber:

- muchos usuarios o clientes finales
- muchas dudas repetidas
- procesos con pagos, reservas, cambios, documentos, onboarding o cancelaciones
- soporte poco montado
- una persona clara a quien contactar

## Que hace el sistema

Por cada dominio:

1. Intenta analizar la web actual:
   - `https://dominio.com`
   - si falla, `http://dominio.com`
2. Visita hasta 8 paginas relevantes del dominio.
3. Extrae titulo, descripcion, texto visible y enlaces utiles.
4. Detecta senales comerciales.
5. Detecta herramientas de soporte o chat.
6. Calcula un score de 0 a 100 con reglas.
7. Usa IA local con Ollama para generar:
   - hipotesis de dolor
   - por que es buen lead
   - persona recomendada
   - plan de accion
   - primer mensaje
   - follow-ups
   - notas de riesgo
8. Guarda el lead en SQLite.
9. Permite exportar todo a CSV.

Si la web actual falla, usa Common Crawl como fallback.

## Importante sobre Common Crawl

Common Crawl no es la fuente principal. Solo se usa si la web actual falla.

El sistema no descarga Common Crawl entero ni archivos WARC completos. Solo descarga fragmentos concretos usando:

- `filename`
- `offset`
- `length`
- header HTTP `Range`

Indice usado:

```text
CC-MAIN-2026-21
```

## Enriquecimiento externo (SerpAPI y Firecrawl)

El pipeline de extraccion funciona en capas con fallback:

```text
1. Firecrawl      extraccion fiable con render de JS   (si hay key)
2. Web actual     scraper local                        (si Firecrawl falla o no hay key)
3. Common Crawl   ultima red de seguridad              (si la web actual falla)
```

SerpAPI se usa para descubrir empresas a partir de un criterio (sector, keywords, pais) y para resolver la web oficial de una empresa por su nombre.

Ambas APIs son opcionales y estan detras de variables de entorno. Si no defines las keys, el sistema sigue funcionando con la web actual + Common Crawl, igual que antes.

```text
SERPAPI_KEY=          (vacio = descubrimiento por criterio desactivado)
FIRECRAWL_KEY=        (vacio = se usa el scraper local)
ENRICHMENT_MOCK=0     (1 = datos simulados para desarrollar sin gastar creditos)
```

Con `ENRICHMENT_MOCK=1` puedes probar todo el flujo sin keys ni coste, usando respuestas simuladas.

## Stack

- Python 3.11+
- FastAPI
- Jinja2
- Bootstrap 5
- CSS propio
- requests
- beautifulsoup4
- warcio
- SQLite
- Ollama con `llama3.1:8b`
- SerpAPI (opcional, para descubrir empresas y resolver su web oficial)
- Firecrawl (opcional, para extraccion fiable con render de JS)

No usa React, Angular ni base de datos externa.

## Estructura del repo

```text
commoncrawl-lead-research/
  app/
    main.py
    config.py
    database.py
    lead_service.py
    run_service.py        # orquestacion en background + progreso
    current_web.py
    commoncrawl.py
    html_tools.py
    scoring.py
    messaging.py
    csv_export.py
    services/
      llm_client.py
      action_planner.py
      chat_assistant.py
      serpapi_client.py    # descubrir empresas / resolver web oficial (gated)
      firecrawl_client.py  # extraccion fiable con render JS (gated)
    templates/
    static/css/app.css
  src/
    main.py
  data/
    pages/
    exports/
    lead_sniper.sqlite3
  domains.txt
  requirements.txt
  abrir_frontend.vbs
```

## Instalacion

Desde la carpeta del proyecto:

```powershell
cd "C:\Users\adria\OneDrive\Escritorio\intake-common-crawl\commoncrawl-lead-research"
```

Crear entorno virtual:

```powershell
python -m venv ..\venv
..\venv\Scripts\Activate.ps1
```

Instalar dependencias:

```powershell
pip install -r requirements.txt
```

## Arrancar la UI

Opcion facil en Windows:

```text
doble clic en abrir_frontend.vbs
```

Eso abre:

```text
http://127.0.0.1:8765
```

Opcion manual:

```powershell
..\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Luego abre:

```text
http://127.0.0.1:8000
```

## Como usar la UI

La UI tiene una barra lateral con tres secciones:

- `Leads`: tabla densa (estilo lemlist) con buscador, filtros y score por empresa.
- `Buscar`: descubrir empresas por criterio o analizar una lista manual.
- `Chat IA`: preguntarle a la IA sobre los leads guardados.

El analisis corre en segundo plano: al lanzarlo, la UI muestra una pagina de progreso en vivo dominio a dominio (extrayendo, detectando senales, redactando con IA, guardado).

### Buscar por criterio (SerpAPI)

En `Buscar`, modo "Busqueda por criterio", escribe algo como:

```text
SaaS de reservas en Espana con onboarding
```

SerpAPI descubre empresas que encajan, resuelve su web oficial y el sistema las analiza.

Requiere `SERPAPI_KEY`. Si no esta configurada, este modo aparece desactivado con un aviso (usa `ENRICHMENT_MOCK=1` para probarlo con datos simulados).

### Analizar una lista manual

En `Buscar`, modo "Lista manual", pega dominios uno por linea:

```text
empresa.com
otraempresa.com
https://app.ejemplo.com/pricing
```

El sistema normaliza cada linea y guarda solo el dominio.

### Revisar leads

En `Leads` veras una tabla con:

- empresa (con favicon) y dominio
- score y categoria
- persona recomendada
- madurez de soporte y fuente

Buscador en vivo, filtros laterales (score, categoria, segmento, madurez, herramienta de soporte, fuente) y clic en una fila para ver el detalle completo.

Al abrir un lead ves:

- mensaje sugerido
- plan de accion
- por que puede ser buen lead
- follow-ups
- senales detectadas

### Chat con IA

En `Chat` puedes preguntar cosas como:

```text
dime los 3 mejores leads y por que
```

```text
que lead deberia contactar primero?
```

```text
resume los leads con peor soporte
```

El chat usa los leads guardados en SQLite como contexto.

## IA local con Ollama

La IA no sustituye el scoring. El score siempre se calcula con reglas.

La IA solo genera campos comerciales:

- `pain_hypothesis`
- `why_this_lead`
- `best_persona_to_contact`
- `contact_priority`
- `action_plan`
- `first_message_angle`
- `first_message`
- `follow_up_1`
- `follow_up_2`
- `risk_notes`

Variables por defecto:

```text
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
OLLAMA_TIMEOUT_SECONDS=300
```

Instalar Ollama:

```text
https://ollama.com/download/windows
```

Descargar el modelo:

```powershell
ollama pull llama3.1:8b
```

Comprobar que funciona:

```powershell
Invoke-WebRequest http://localhost:11434/api/tags
```

Probar el modelo:

```powershell
ollama run llama3.1:8b "hola"
```

La primera respuesta puede tardar bastante porque Ollama carga el modelo en memoria. En esta maquina puede tardar mas de un minuto.

Si quieres subir el timeout:

```powershell
$env:OLLAMA_TIMEOUT_SECONDS="300"
```

Si Ollama falla, el lead se guarda igualmente usando mensajes de fallback.

## Score

El score va de 0 a 100.

Bloques:

- `volume_score` 0-30  
  Senales de app, marketplace, usuarios, reviews, pricing, login, signup, ubicaciones, etc.

- `support_complexity_score` 0-25  
  Senales de pagos, reservas, documentos, cancelaciones, onboarding, cambios, billing, API, etc.

- `low_support_maturity_score` 0-25  
  Sube cuando no hay herramienta seria de soporte, solo email, formulario, WhatsApp, FAQ simple o soporte poco estructurado.

- `contactability_score` 0-10  
  Contacto, about, equipo, founder, careers, etc.

- `timing_score` 0-10  
  Jobs, hiring, crecimiento, expansion, nuevas ciudades o movimiento.

Categorias:

```text
85-100  Sniper lead
70-84   Muy buen lead
55-69   Revisar manualmente
0-54    Descartar por ahora
```

## Senales que detecta

Herramientas de soporte/chat:

- Intercom
- Crisp
- Zendesk
- Help Scout
- HubSpot
- Tidio
- Chatwoot
- Freshdesk
- Drift
- Gorgias

Senales de volumen:

- app
- marketplace
- usuarios
- reviews
- pricing
- login
- signup
- ubicaciones
- reservas
- comunidades

Senales de complejidad:

- pagos
- billing
- facturacion
- refunds
- cancelaciones
- documentos
- verificacion
- reservas
- onboarding
- subscription
- API
- webhooks

Senales de baja madurez de soporte:

- no se detecta herramienta de soporte
- email de contacto
- formulario
- WhatsApp
- FAQ simple
- no se ve help center claro
- no se ve chat

## Datos generados

SQLite:

```text
data/lead_sniper.sqlite3
```

HTML guardado:

```text
data/pages/
```

CSV exportado:

```text
data/exports/leads_export.csv
```

## CSV

El CSV incluye, entre otras, estas columnas:

- `company`
- `domain`
- `final_url`
- `title`
- `description`
- `segment`
- `business_model`
- `volume_signals`
- `support_complexity_signals`
- `support_maturity_signals`
- `detected_support_tools`
- `volume_score`
- `support_complexity_score`
- `low_support_maturity_score`
- `contactability_score`
- `timing_score`
- `total_score`
- `category`
- `support_maturity`
- `pain_hypothesis`
- `why_this_lead`
- `best_persona_to_contact`
- `contact_priority`
- `action_plan`
- `first_message`
- `follow_up_1`
- `follow_up_2`
- `risk_notes`
- `source`
- `status`
- `created_at`

## CLI

Tambien puedes ejecutar sin UI:

```powershell
..\venv\Scripts\python.exe src\main.py
```

Con parametros:

```powershell
..\venv\Scripts\python.exe src\main.py --domains domains.txt --output data/exports/leads_export.csv --limit 10
```

## Problemas comunes

### `ollama` no se reconoce

Ollama no esta instalado o no esta en el PATH.

Solucion:

```text
https://ollama.com/download/windows
```

Cierra y vuelve a abrir PowerShell despues de instalar.

### `Connection refused` en `localhost:11434`

Ollama no esta arrancado.

Solucion:

```powershell
ollama serve
```

O abre Ollama desde el menu Inicio.

### `Read timed out`

Ollama esta activo, pero el modelo tarda mucho.

Solucion:

```powershell
$env:OLLAMA_TIMEOUT_SECONDS="300"
```

La primera respuesta suele tardar mas.

### El chat responde lento

Normal con modelos locales. `llama3.1:8b` da mejores mensajes que `gemma2:2b` pero pide algo mas de maquina. Si vas justo de recursos, puedes volver a un modelo mas ligero con `OLLAMA_MODEL`.

## Avisos importantes

Las senales son hipotesis. Hay que revisar cada lead antes de contactar.

No menciones Common Crawl, scraping ni que la web ha sido analizada automaticamente en mensajes comerciales.

No se scrapea LinkedIn.

No se intentan emails personales.

Si `source` es `commoncrawl`, revisa la web actual antes de contactar porque Common Crawl puede estar desactualizado.
