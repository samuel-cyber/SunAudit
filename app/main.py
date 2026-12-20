from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .audit import audit, find_fix
from .demos import DEMOS, prepared_reply_spec
from .schema import DEFAULT_APPLIANCES, DEFAULT_SELECTION, AuditRequest, ExtractRequest, VendorReplyRequest

app = FastAPI(title="SunAudit")
STATIC = Path(__file__).resolve().parent.parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/video/cards.html", include_in_schema=False)
def video_cards():
    return FileResponse(STATIC.parent / "video" / "cards.html")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/demos")
def demos():
    return {
        "demos": [{"id": d["id"], "name": d["name"], "expected": d["expected"], "text": d["text"],
                   "spec": d["spec"].model_dump(), "reply": d["reply"]} for d in DEMOS],
        "appliances": {k: v.model_dump() for k, v in DEFAULT_APPLIANCES.items()},
        "default_selection": DEFAULT_SELECTION,
    }


@app.post("/api/audit")
def run_audit(req: AuditRequest):
    return audit(req.spec, req.appliances, req.season)


@app.post("/api/fix")
def fix(req: AuditRequest):
    return find_fix(req.spec, req.appliances)


@app.post("/api/extract")
def extract(req: ExtractRequest):
    from .extract import ExtractionError, extract_quote
    if not req.text.strip() and not req.image_base64:
        raise HTTPException(400, "Paste the quote text first.")
    try:
        spec = extract_quote(req.text, req.image_base64, req.image_mime)
    except ExtractionError as e:
        raise HTTPException(503, str(e))
    return {"spec": spec.model_dump()}


@app.post("/api/vendor-reply")
def vendor_reply(req: VendorReplyRequest):
    from .extract import ExtractionError, diff_specs, merge_vendor_reply
    if not req.reply_text.strip():
        raise HTTPException(400, "Paste the vendor's reply first.")
    note = None
    try:
        new_spec, changes = merge_vendor_reply(req.spec, req.reply_text)
    except ExtractionError as e:
        prepared = prepared_reply_spec(req.reply_text)
        if prepared is None:
            raise HTTPException(503, str(e))
        new_spec = prepared
        changes = diff_specs(req.spec, new_spec)
        note = "AI reader unavailable; used the prepared parse of this demo reply."
    before = audit(req.spec, req.appliances, req.season)
    after = audit(new_spec, req.appliances, req.season)
    return {"new_spec": new_spec.model_dump(), "changes": changes, "audit_before": before,
            "audit_after": after, "note": note}
