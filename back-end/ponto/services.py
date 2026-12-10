from calendar import monthrange
from datetime import datetime
from zoneinfo import ZoneInfo
from django.utils import timezone
from .models import Configuracao, Empresa

CHAVE_PRAZO_DECISAO = "dia_prazo_decisao"

def obter_dia_prazo_decisao() -> int:
    configuracao = Configuracao.objects.get(chave=CHAVE_PRAZO_DECISAO)
    dia = int(configuracao.valor)

    if not 1 <= dia <= 31:
        raise ValueError(f"Dia do Prazo Invalido: {dia}")
    return dia

def calcular_prazo_decisao(criado_em: datetime) -> datetime:
    empresa= Empresa.objects.get()
    fuso = ZoneInfo(empresa.fuso_horario)
    criado_local = criado_em.astimezone(fuso)
    ano, mes = criado_local.year, criado_local.month + 1

    if mes == 13:
        ano, mes = ano + 1, 1
    
    ultimo_dia = monthrange(ano, mes)[1]
    dia = min(obter_dia_prazo_decisao(), ultimo_dia)
    return datetime(ano, mes, dia, 23, 59, 59, tzinfo=fuso)

def prazo_expirado(criado_em: datetime, agora: datetime | None= None)-> bool:
    agora = agora or timezone.now() 
    return agora > calcular_prazo_decisao(criado_em)
