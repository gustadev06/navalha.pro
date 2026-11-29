from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import apenas_dono
from app.api.routes.erros_doc import PROTEGIDA
from app.db.session import get_db
from app.models.usuario import Usuario
from app.schemas.painel import FaltasCliente, PainelSemana
from app.services.painel_service import PainelService

router = APIRouter(prefix="/painel", tags=["Painel do dono"])


@router.get(
    "/semana",
    response_model=PainelSemana,
    summary="Métricas da semana",
    description="RF22 a RF24: atendimentos por barbeiro, horários de pico, faturamento por serviço e planos.",
    responses=PROTEGIDA,
)
def semana(
    inicio: date | None = Query(default=None, description="Segunda-feira da semana. Padrão: semana atual."),
    _: Usuario = Depends(apenas_dono),
    db: Session = Depends(get_db),
):
    return PainelService(db).semana(inicio)


@router.get("/faltas", response_model=list[FaltasCliente], summary="Faltas por cliente", description="RF25.", responses=PROTEGIDA)
def faltas(_: Usuario = Depends(apenas_dono), db: Session = Depends(get_db)):
    return PainelService(db).faltas_por_cliente()
