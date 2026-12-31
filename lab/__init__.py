"""Laboratório de votações da Câmara — pipeline da base."""
from . import contratos, legislativo, objetos

contratos.registrar(legislativo.TABELAS)
contratos.registrar(objetos.TABELAS)
