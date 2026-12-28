"""Laboratório de votações da Câmara — pipeline da base."""
from . import contratos, legislativo

contratos.registrar(legislativo.TABELAS)
