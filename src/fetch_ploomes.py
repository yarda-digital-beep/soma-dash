#!/usr/bin/env python3
"""Coleta dados do Ploomes e gera data.json para o Dashboard Comercial Soma.

Uso: PLOOMES_USER_KEY=... python3 fetch_ploomes.py [saida.json]
"""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone, timedelta

BASE = "https://api2.ploomes.com"
KEY = os.environ["PLOOMES_USER_KEY"]
EMPRESA_FIELD = "deal_5FF25D14-43CB-47B5-9984-044D0B37616F"
TIPO_FIELD = "deal_04F53108-0E41-478C-BFF6-5242F3D0136E"  # Tipo de Contrato (Pontual/Recorrente)
PAGE = 300


def get(path, params):
    url = f"{BASE}/{path}?" + urllib.parse.urlencode(params, safe="$(),;=' /")
    url = url.replace(" ", "+")
    for attempt in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Key": KEY})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["value"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt * 2)
                continue
            raise
        except Exception:
            time.sleep(2 ** attempt * 2)
    raise RuntimeError(f"falha ao buscar {path}")


def get_all(path, params, key="Id"):
    """Paginação por Id crescente (mais estável que $skip)."""
    out, last = [], 0
    base_filter = params.pop("$filter", None)
    while True:
        f = f"{key} gt {last}" + (f" and ({base_filter})" if base_filter else "")
        page = get(path, {**params, "$filter": f, "$orderby": f"{key} asc", "$top": PAGE})
        out += page
        if len(page) < PAGE:
            return out
        last = page[-1][key]
        time.sleep(0.4)


def day(s):
    return s[:10] if s else None


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "data.json"

    pipelines = get("Deals@Pipelines", {"$select": "Id,Name,Archived", "$expand": "Stages($select=Id,Name,Ordination)"})
    users = get_all("Users", {"$select": "Id,Name"})
    lob = get_all("Contacts@LinesOfBusiness", {"$select": "Id,Name"})
    empresas = get("Fields", {
        "$filter": f"Key eq '{EMPRESA_FIELD}'",
        "$expand": "OptionsTable($expand=Options($select=Id,Name))",
    })[0]["OptionsTable"]["Options"]

    loss = get_all("Deals@LossReasons", {"$select": "Id,Name"})
    origins = get_all("Contacts@Origins", {"$select": "Id,Name"})
    tipos = get("Fields", {
        "$filter": f"Key eq '{TIPO_FIELD}'",
        "$expand": "OptionsTable($expand=Options($select=Id,Name))",
    })[0]["OptionsTable"]["Options"]

    deals = get_all("Deals", {
        "$select": "Id,Title,ContactId,OwnerId,StatusId,Amount,CreateDate,FinishDate,PipelineId,LastQuoteId,StageId,LastUpdateDate,LossReasonId,OriginId",
        "$expand": f"OtherProperties($filter=FieldKey eq '{EMPRESA_FIELD}' or FieldKey eq '{TIPO_FIELD}';$select=FieldKey,ObjectValueId)",
    })
    quotes = get_all("Quotes", {"$select": "Id,DealId,ContactId,OwnerId,Amount,CreateDate"})

    contact_ids = {d["ContactId"] for d in deals if d.get("ContactId")}
    contacts = get_all("Contacts", {
        "$select": "Id,Name,TypeId,LineOfBusinessId,CNAECode,StateId",
        "$expand": "City($select=Id;$expand=State($select=Short)),State($select=Short)",
    })

    # ---- compacta ----
    C = {}
    for c in contacts:
        if c["Id"] not in contact_ids:
            continue
        uf = (c.get("State") or {}).get("Short") or ((c.get("City") or {}).get("State") or {}).get("Short")
        C[c["Id"]] = [c["Name"], uf, c.get("LineOfBusinessId"), (c.get("CNAECode") or "")[:2] or None]

    D = []
    for d in deals:
        props = {p["FieldKey"]: p.get("ObjectValueId") for p in d.get("OtherProperties") or []}
        emp, tipo = props.get(EMPRESA_FIELD), props.get(TIPO_FIELD)
        D.append([d["Id"], d["ContactId"], d["OwnerId"], d["StatusId"], round(d["Amount"] or 0, 2),
                  day(d["CreateDate"]), day(d["FinishDate"]), d["PipelineId"], emp, (d.get("Title") or "")[:80], d.get("StageId"), day(d.get("LastUpdateDate")), d.get("LossReasonId"), d.get("OriginId"), tipo])

    Q = [[q["Id"], q.get("DealId"), q.get("ContactId"), q.get("OwnerId"), round(q.get("Amount") or 0, 2), day(q["CreateDate"])]
         for q in quotes]

    brt = timezone(timedelta(hours=-3))
    data = {
        "generatedAt": datetime.now(brt).isoformat(timespec="minutes"),
        "pipelines": {p["Id"]: p["Name"] for p in pipelines if not p.get("Archived")},
        "users": {u["Id"]: u["Name"] for u in users},
        "empresas": {o["Id"]: o["Name"] for o in empresas},
        "lossReasons": {l["Id"]: l["Name"] for l in loss},
        "origins": {o["Id"]: o["Name"] for o in origins},
        "tipos": {o["Id"]: o["Name"] for o in tipos},
        "segmentos": {l["Id"]: l["Name"] for l in lob},
        "dealCols": ["id", "contact", "owner", "status", "amount", "created", "finished", "pipeline", "empresa", "title", "stage", "updated", "lossReason", "origin", "tipo"],
        "stages": {st["Id"]: st["Name"] for p in pipelines for st in (p.get("Stages") or [])},
        "deals": D,
        "quoteCols": ["id", "deal", "contact", "owner", "amount", "created"],
        "quotes": Q,
        "contactCols": ["name", "uf", "segmento", "cnae2"],
        "contacts": C,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print(f"ok: {len(D)} negócios, {len(Q)} propostas, {len(C)} empresas -> {out_path}")


if __name__ == "__main__":
    main()
