"""FastAPI app. Routes:

    GET  /                          → client list
    GET  /clients/{id}              → quarterly entry form (the main screen)
    POST /clients/{id}/report       → save report, redirect to summary
    GET  /reports/{id}              → summary page with download buttons
    GET  /reports/{id}/sacs.pdf     → SACS PDF
    GET  /reports/{id}/tcc.pdf      → TCC PDF
"""
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import db
import calc
import pdf_gen

BASE = Path(__file__).parent
templates = Jinja2Templates(directory=str(BASE / "templates"))
templates.env.filters["money"] = calc.money

app = FastAPI(title="AW Client Report Portal")
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")


@app.on_event("startup")
def _startup():
    db.init()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html", {"request": request, "clients": db.list_clients()}
    )


@app.get("/clients/{client_id}", response_class=HTMLResponse)
def client_form(client_id: int, request: Request):
    client = db.get_client(client_id)
    if not client:
        raise HTTPException(404)
    accounts = db.get_accounts(client_id)
    last = db.latest_balances(client_id)
    period = _suggested_period()
    return templates.TemplateResponse(
        "report_form.html",
        {
            "request": request,
            "client": client,
            "accounts": accounts,
            "last": last,
            "period": period,
        },
    )


@app.post("/clients/{client_id}/report")
async def submit_report(client_id: int, request: Request):
    client = db.get_client(client_id)
    if not client:
        raise HTTPException(404)

    form = await request.form()
    period = form.get("period") or _suggested_period()

    balances = {}
    for k, v in form.items():
        if k.startswith("acct_"):
            balances[k.removeprefix("acct_")] = _num(v)
        elif k in ("private_reserve", "schwab_cash", "trust_value"):
            balances[k] = _num(v)

    report_id = db.save_report(client_id, period, balances)
    return RedirectResponse(url=f"/reports/{report_id}", status_code=303)


@app.get("/reports/{report_id}", response_class=HTMLResponse)
def report_summary(report_id: int, request: Request):
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(404)
    client = db.get_client(report["client_id"])
    accounts = db.get_accounts(report["client_id"])
    sacs = calc.sacs_numbers(client, report["balances"])
    tcc = calc.tcc_numbers(client, accounts, report["balances"])
    return templates.TemplateResponse(
        "report_summary.html",
        {
            "request": request,
            "report": report,
            "client": client,
            "sacs": sacs,
            "tcc": tcc,
        },
    )


@app.get("/reports/{report_id}/sacs.pdf")
def sacs_pdf(report_id: int, request: Request):
    report, client, _, sacs, _ = _load_report_ctx(report_id)
    html = templates.get_template("pdf/sacs.html").render(
        request=request, report=report, client=client, sacs=sacs, money=calc.money
    )
    pdf = pdf_gen.render_pdf(html)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="sacs-{client["name1"].split()[-1].lower()}-{report["period_label"].replace(" ","-").lower()}.pdf"'},
    )


@app.get("/reports/{report_id}/tcc.pdf")
def tcc_pdf(report_id: int, request: Request):
    report, client, accounts, _, tcc = _load_report_ctx(report_id)
    html = templates.get_template("pdf/tcc.html").render(
        request=request, report=report, client=client, accounts=accounts, tcc=tcc, money=calc.money
    )
    pdf = pdf_gen.render_pdf(html)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="tcc-{client["name1"].split()[-1].lower()}-{report["period_label"].replace(" ","-").lower()}.pdf"'},
    )


# --- helpers ---------------------------------------------------------------

def _load_report_ctx(report_id: int):
    report = db.get_report(report_id)
    if not report:
        raise HTTPException(404)
    client = db.get_client(report["client_id"])
    accounts = db.get_accounts(report["client_id"])
    sacs = calc.sacs_numbers(client, report["balances"])
    tcc = calc.tcc_numbers(client, accounts, report["balances"])
    return report, client, accounts, sacs, tcc


def _num(v) -> float:
    if v is None or v == "":
        return 0.0
    try:
        return float(str(v).replace(",", "").replace("$", "").strip())
    except ValueError:
        return 0.0


def _suggested_period() -> str:
    today = date.today()
    q = (today.month - 1) // 3 + 1
    return f"Q{q} {today.year}"
