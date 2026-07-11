from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse

from prospectsift import AnalysisConfig, analyze_domain
from prospectsift.providers.extraction.requests import RequestsProvider

app = FastAPI(title="ProspectSift Demo")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return _page()


@app.post("/", response_class=HTMLResponse)
def analyze(domain: str = Form(...)) -> str:
    try:
        result = analyze_domain(
            domain,
            config=AnalysisConfig(max_pages=3, extraction_providers=("requests",)),
            providers=[RequestsProvider()],
        )
        body = f"""
        <section>
          <h2>{result.company}</h2>
          <p><strong>{result.domain}</strong> scored <strong>{result.score.total}</strong> ({result.category}).</p>
          <p>{result.title}</p>
          <h3>Signals</h3>
          <ul>{''.join(f'<li>{s.group}: {s.name}</li>' for s in result.signals[:20])}</ul>
        </section>
        """
    except Exception as exc:
        body = f"<p class='error'>{str(exc)}</p>"
    return _page(body)


def _page(body: str = "") -> str:
    return f"""
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>ProspectSift Demo</title>
        <style>
          body {{ font-family: system-ui, sans-serif; max-width: 920px; margin: 40px auto; padding: 0 20px; color: #18202f; }}
          form {{ display: flex; gap: 8px; margin: 24px 0; }}
          input {{ flex: 1; padding: 10px 12px; border: 1px solid #ccd2dd; border-radius: 6px; }}
          button {{ padding: 10px 14px; border: 0; border-radius: 6px; background: #2454d6; color: white; font-weight: 700; }}
          section {{ border: 1px solid #e4e7ec; border-radius: 8px; padding: 18px; }}
          .error {{ color: #b42318; }}
        </style>
      </head>
      <body>
        <h1>ProspectSift</h1>
        <p>Open-source company research and lead scoring with configurable providers and local AI support.</p>
        <form method="post">
          <input name="domain" placeholder="example.com" autocomplete="off">
          <button type="submit">Analyze</button>
        </form>
        {body}
      </body>
    </html>
    """
