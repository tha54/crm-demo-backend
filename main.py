
from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List
from datetime import datetime, timedelta
from io import BytesIO
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

app = FastAPI()

# Données en mémoire
factures = []
facture_id_counter = 1

class Facture(BaseModel):
    id: int
    client: str
    mois: str
    montant: float

@app.post("/facturation/creer-plan", response_model=List[Facture])
def creer_plan(client: str = Form(...), montant: float = Form(...), debut: str = Form(...), duree: int = Form(...)):
    global facture_id_counter
    plan = []
    try:
        date_debut = datetime.strptime(debut, "%Y-%m")
    except ValueError:
        raise HTTPException(status_code=400, detail="Format de date invalide. Utilisez AAAA-MM.")
    for i in range(duree):
        date_facture = (date_debut + timedelta(days=30*i)).strftime("%Y-%m")
        facture = Facture(
            id=facture_id_counter,
            client=client,
            mois=date_facture,
            montant=montant
        )
        factures.append(facture)
        plan.append(facture)
        facture_id_counter += 1
    return plan

@app.get("/factures", response_model=List[Facture])
def get_factures():
    return factures

@app.get("/factures/{facture_id}/pdf")
def generer_pdf(facture_id: int):
    facture = next((f for f in factures if f.id == facture_id), None)
    if not facture:
        raise HTTPException(status_code=404, detail="Facture non trouvée")
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    c.setFont("Helvetica", 12)
    lignes = [
        "Cabinet d'expertise comptable",
        "",
        f"Facture N° {facture.id}",
        f"Client : {facture.client}",
        f"Mois : {facture.mois}",
        f"Montant : {facture.montant:.2f} €",
        "",
        "Merci de votre confiance."
    ]
    for i, line in enumerate(lignes):
        c.drawString(50, 800 - i * 20, line)
    c.showPage()
    c.save()
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/pdf", headers={{
        "Content-Disposition": f"attachment; filename=facture_{facture.id}.pdf"
    }})
