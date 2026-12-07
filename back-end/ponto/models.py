from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models import F, Q
from .fusos import FUSOS_HORARIOS
from django.conf import settings

class Empresa(models.Model):
    razaosocial = models.CharField(max_length=200)
    cnpj = models.CharField('CNPJ',max_length=14, unique=True) 
    fuso_horario = models.CharField(max_length=100, choices=FUSOS_HORARIOS, default='America/Sao_Paulo')
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'empresas'

    def __str__(self) -> str:
        return self.razaosocial


class Cargo(models.Model):
    descricao = models.CharField(max_length=100)

    class Meta:
        db_table = 'cargo'

    def __str__(self):
        return self.descricao

class Usuario(AbstractUser):
    class Perfil(models.TextChoices):
        FUNCIONARIO = 'FUNCIONARIO', 'Funcionário'
        GESTOR = 'GESTOR', 'Gestor'
        RH = 'RH', 'Recursos Humanos'
        ADMINISTRADOR = 'ADMINISTRADOR', 'Administrador'

    class Regime(models.TextChoices):
        CLT = 'CLT', 'CLT'
        PJ = 'PJ', 'PJ'
        AUTONOMO = 'AUTONOMO', 'Autônomo'
        MENOR_APRENDIZ = 'MENOR_APRENDIZ', 'Menor Aprendiz'
        ESTAGIO = 'ESTAGIO', 'Estágio'
    
    username = models.CharField("login", max_length=32, unique=True)
    email = models.EmailField(unique=True)
    perfil = models.CharField(max_length=20, choices=Perfil.choices, default=Perfil.FUNCIONARIO)
    regime = models.CharField(max_length=20, choices=Regime.choices, default=Regime.CLT)
    cpf = models.CharField(max_length=20, unique=True)
    cargo = models.ForeignKey(Cargo, on_delete=models.PROTECT)
    carga_horaria = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)

    REQUIRED_FIELDS = ['email', 'perfil', 'regime', 'cpf', 'cargo', 'carga_horaria']

    class Meta:
        db_table = 'usuarios'

class Configuracao(models.Model):
    class TipoDado(models.TextChoices):
        INTEIRO = 'INTEIRO', 'Numero Inteiro'
        BOOLEANO = 'BOOLEANO', 'Sim ou Não'
        DIA_DO_MES = 'DIA_DO_MES', 'Dia do Mês'
        MES_REFERENCIA = 'MES_REFERENCIA', 'Mês de Referência'
        COMPORTAMENTO = 'COMPORTAMENTO', 'Comportamento'

    chave = models.CharField(max_length=60, unique=True)
    valor = models.CharField(max_length=200)
    tipo_dado = models.CharField(max_length=20, choices=TipoDado.choices)
    atualizado_em = models.DateTimeField(auto_now=True)
    atualizado_por = models.ForeignKey(settings.AUTH_USER_MODEL,  null=True, blank=True, on_delete=models.SET_NULL, related_name='configuracoes_alteradas')

    class Meta:
        db_table = 'configuracoes'

    def __str__(self) -> str:
        return f"{self.chave} = {self.valor}"

class HistoricoConfiguracao(models.Model):
    configuracao = models.ForeignKey(Configuracao, on_delete=models.PROTECT, related_name='historico')
    valor_anterior = models.CharField(max_length=200)
    valor_novo = models.CharField(max_length=200)
    alterado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='historico_configuracoes')
    alterado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'historico_configuracoes'

    def __str__(self) -> str:
        return f"{self.configuracao.chave}: {self.valor_anterior} -> {self.valor_novo}"

class TipoBatida(models.TextChoices):
    ENTRADA = 'ENTRADA', 'Entrada'
    SAIDA_ALMOCO = 'SAIDA_ALMOCO', 'Saída Almoço'
    RETORNO_ALMOCO = 'RETORNO_ALMOCO', 'Retorno Almoço'
    SAIDA = 'SAIDA', 'Saída'


class Jornada(models.Model):
    class DiaDaSemana(models.TextChoices):
        DOMINGO = 0, 'Domingo'
        SEGUNDA = 1, 'Segunda-feira'
        TERCA = 2, 'Terça-feira'
        QUARTA = 3, 'Quarta-feira'
        QUINTA = 4, 'Quinta-feira'
        SEXTA = 5, 'Sexta-feira'
        SABADO = 6, 'Sábado'

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='jornadas')
    dia_da_semana = models.SmallIntegerField(choices=DiaDaSemana.choices)
    entrada = models.TimeField(null=True, blank=True)
    saida_almoco = models.TimeField(null=True, blank=True)
    retorno_almoco = models.TimeField(null=True, blank=True)
    saida = models.TimeField(null=True, blank=True)

    class Meta:
        db_table = 'usuario_jornadadetrabalho'
        constraints = [
            models.UniqueConstraint(
                fields=['usuario', 'dia_da_semana'], 
                name='uma_jornada_por_dia'
            ),
            models.CheckConstraint(
                condition=(
                    Q(entrada__isnull=True, saida_almoco__isnull=True, retorno_almoco__isnull=True, saida__isnull=True) |
                    Q(entrada__isnull=False, saida_almoco__isnull=False, retorno_almoco__isnull=False, saida__isnull=False)
                ),
            name="jornada_completa_ou_folga",
            ),
            models.CheckConstraint(
                condition=(
                    Q(entrada__isnull=True) |
                    (
                        Q(entrada__lt=F("saida_almoco")) &
                        Q(saida_almoco__lt=F("retorno_almoco")) &
                        Q(retorno_almoco__lt=F("saida"))
                    )
                ),
            name="horarios_em_ordem"
            )
        ]

    def __str__(self) -> str:
        return f"{self.usuario} - {self.get_dia_da_semana_display()}"

class RegistroPonto(models.Model):
    class Origem(models.TextChoices):
        BATIDA = "BATIDA", "Batida",
        INCLSAO = "INCLUSAO", "Inclusão",
        AJUSTE = "AJUSTE", "Ajuste",
        ANULACAO = "ANULACAO", "Anulação"

    funcionario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='registros_pontos')
    data_hora = models.DateTimeField()
    tipo = models.CharField(max_length=20, choices=TipoBatida.choices)
    origem = models.CharField(max_length=20, choices=Origem.choices)
    referencia = models.ForeignKey('self', on_delete=models.PROTECT, related_name='correcoes')
    solicitacao = models.ForeignKey('SolicitacaoAjuste', null=True, blank=True, on_delete=models.PROTECT, related_name="registros")

    class Meta:
        db_table = 'registros_ponto'
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(origem__in=["BATIDA", "INCLUSAO"], referencia__isnull=True) |
                    Q(origem__in=["AJUSTE", "ANULACAO"], referencia__isnull=False)
                ),
                name="referencia_coerente_com_origem"
            )
        ]

    def __str__(self) -> str:
        return f"{self.funcionario} - {self.get_tipo_display()} - {self.data_hora.strftime('%d/%m/%Y %H:%M:%S')}"

class SolicitacaoAjuste(models.Model):
    class Tipo(models.TextChoices):
        AJUSTE = "AJUSTE", "Ajuste"
        INCLUSAO = "INCLUSAO", "Inclusão"
        EXCLUSAO = "EXCLUSAO", "Exclusão"

    class Status(models.TextChoices):
        PENDENTE = "PENDENTE", "Pendente"
        APROVADA = "APROVADA", "Aprovada"
        REJEITADA = "REJEITADA", "Rejeitada"
        EXPIRADA = "EXPIRADA", "Expirada"

    funcionario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='solicitacoes_ajuste')
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    registro_original = models.ForeignKey(RegistroPonto, on_delete=models.PROTECT, related_name='solicitacoes', null=True, blank=True)
    data_hora_alvo = models.DateTimeField()
    tipo_alvo = models.CharField(max_length=20, choices=TipoBatida.choices)
    horario_solicitado = models.DateTimeField(null=True, blank=True)
    justificativa = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDENTE)
    criado_em = models.DateTimeField(auto_now_add=True)
    decidida_em = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "solicitacoes_ajuste"
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(tipo__in=["ajuste", "exclusao"], registro_original__isnull=False) |
                    Q(tipo="inclusao", registro_original__isnull=True)
                ),
                name="registro_coerente_com_tipo"
            ),
            models.CheckConstraint(
                condition=(
                    Q(tipo__in=["ajuste", "inclusao"], horario_solicitado__isnull=False) |
                    Q(tipo="exclusao", horario_solicitado__isnull=True)
                ),
                name="horario_coerente_com_tipo"
            ),
            models.UniqueConstraint(
                fields=["funcionario", "data_hora_alvo", "tipo_alvo"],
                condition=Q(status="PENDENTE"),
                name="uma_pendencia_por_horario_tipo"
            )
        ]

    def __str__(self) -> str:
        return f"{self.funcionario} - {self.get_tipo_display()} - {self.get_status_display()}"

class DecisaoAjuste(models.Model):
    class Papel(models.TextChoices):
        GESTOR = "GESTOR", "Gestor"
        RH = "RH", "Recursos Humanos"
    
    class Decisao(models.TextChoices):
        APROVADA = "APROVADA", "Aprovada"
        REJEITADA = "REJEITADA", "Rejeitada"

    solicitacao = models.ForeignKey(SolicitacaoAjuste, on_delete=models.PROTECT, related_name="decisoes")
    aprovador = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="decisoes_ajuste")
    papel = models.CharField(max_length=10, choices=Papel.choices)
    decisao = models.CharField(max_length=10, choices=Decisao.choices)
    decidido_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "decisoes_ajuste"
        constraints = [
            models.UniqueConstraint(
                fields = ["solicitacao", "papel"],
                name = "um_voto_por_papel"
            )
        ]

    def __str__(self) -> str:
        return f"{self.get_papel_display()} - {self.get_decisao_display()}"