# Copyright 2018, Qualita Seguranca e Saude Ocupacional. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
# ==============================================================================
"""Geração de XML dos eventos do eSocial.

O leiaute S-1.3 é baseado em nomes de campos (camelCase) e na ordem definida
pelos XSDs oficiais.  Este módulo monta o XML a partir de um dicionário Python
com os mesmos nomes do leiaute, valida contra o XSD e, opcionalmente, assina.

Exemplo::

    from esocial.events import build_event

    tree = build_event("S-2220", {
        "ideEvento": {"indRetif": 1, "tpAmb": 2, "procEmi": 1, "verProc": "NRCore 1.0"},
        "ideEmpregador": {"tpInsc": 1, "nrInsc": "12345678000199"},
        "ideVinculo": {"cpfTrab": "12345678901", "matricula": "0001"},
        "exMedOcup": {
            "tpExameOcup": 1,
            "aso": {
                "dtAso": "2026-12-01",
                "resAso": 1,
                "exame": [{"dtExm": "2026-11-30", "procRealizado": "0101", "ordExame": 1}],
                "medico": {"nmMed": "Medico Exemplo", "nrCRM": "12345", "ufCRM": "SP"},
            },
        },
    })
"""

import datetime
import re
from copy import deepcopy

from lxml import etree

import esocial
from esocial import xml
from esocial.utils import normalize_text

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover - Python < 3.9
    ZoneInfo = None


# Catálogo dos eventos mais usados pelo NRCore.
# A chave é o código do evento; o valor contém o elemento raiz do evento e o
# nome do arquivo XSD (sem extensão).
EVENTOS = {
    "S-2210": {"root": "evtCAT", "xsd": "evtCAT", "nome": "CAT"},
    "S-2220": {"root": "evtMonit", "xsd": "evtMonit", "nome": "Monitoramento da Saúde do Trabalhador"},
    "S-2230": {"root": "evtAfastTemp", "xsd": "evtAfastTemp", "nome": "Afastamento Temporário"},
    "S-2240": {"root": "evtExpRisco", "xsd": "evtExpRisco", "nome": "Condições Ambientais do Trabalho"},
    "S-2299": {"root": "evtDeslig", "xsd": "evtDeslig", "nome": "Desligamento"},
}


def _version_token():
    """Converte S-1.3 em v_S_01_03_00 (namespace do XSD)."""
    version = esocial.__esocial_version__
    match = re.match(r"^S-(\d+)\.(\d+)$", version)
    if not match:
        raise ValueError("Versão de leiaute não suportada: {}".format(version))
    major, minor = match.groups()
    return "v_S_{:02d}_{:02d}_00".format(int(major), int(minor))


def namespace(event_type):
    """Namespace XML do evento (ex.: evtMonit/v_S_01_03_00)."""
    info = EVENTOS.get(event_type)
    if not info:
        raise ValueError("Evento não suportado: {}".format(event_type))
    return "http://www.esocial.gov.br/schema/evt/{}/{}".format(info["xsd"], _version_token())


def _only_digits_or_alnum(value):
    return re.sub(r"[^0-9A-Za-z]", "", str(value)).upper()


def gerar_id_evento(empregador, when=None, seq=1):
    """Gera o Id do evento conforme o MOD (ID + inscrição + data/hora + sequencial).

    ``empregador`` deve conter ``tpInsc`` e ``nrInsc``.  Para CNPJ, use
    ``use_full=True`` quando a natureza jurídica exigir a inscrição completa.
    """
    if not empregador or "tpInsc" not in empregador or "nrInsc" not in empregador:
        raise ValueError("empregador com tpInsc e nrInsc é obrigatório")

    tp_insc = str(empregador["tpInsc"])
    nr_insc = _only_digits_or_alnum(empregador["nrInsc"])
    full = bool(empregador.get("use_full")) or tp_insc == "2"
    base = nr_insc[:14] if full or len(nr_insc) <= 11 else nr_insc[:8]
    base = base.ljust(14, "0")

    if when is None:
        try:
            when = datetime.datetime.now(ZoneInfo("America/Sao_Paulo"))
        except Exception:  # Windows sem tzdata: Brasil não usa horário de verão
            when = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=3)
    if isinstance(when, str):
        when = datetime.datetime.fromisoformat(when)
    stamp = when.strftime("%Y%m%d%H%M%S")
    return "ID{}{}{}{:05d}".format(tp_insc, base, stamp, int(seq))


def _add(parent, key, value, ns):
    if value is None or value == "" or value == [] or value == {}:
        return
    if key.startswith("@"):
        parent.set(key[1:], str(value))
        return
    if isinstance(value, list):
        for item in value:
            _add(parent, key, item, ns)
        return
    if isinstance(value, bool):
        raise ValueError(
            "O campo {!r} é booleano; o eSocial usa 'S'/'N' ou 0/1. "
            "Informe o valor explicitamente.".format(key)
        )
    child = etree.SubElement(parent, "{{{}}}{}".format(ns, key))
    if isinstance(value, dict):
        for child_key, child_value in value.items():
            _add(child, child_key, child_value, ns)
    else:
        child.text = normalize_text(str(value))


def build_event(event_type, data, event_id=None, validate=False):
    """Monta o XML de um evento do eSocial.

    Parameters
    ----------
    event_type : str
        Código do evento, ex.: ``S-2220``.
    data : dict
        Dicionário com os campos do leiaute, na ordem do XSD.  As chaves
        ``@Id`` e ``@`` são tratadas como atributos.
    event_id : str, optional
        Id do evento.  Se omitido, usa ``data['@Id']`` ou gera um novo.
    validate : bool
        Se ``True``, valida contra o XSD oficial e lança
        ``esocial.xml.XMLValidateError`` em caso de erro.  O XSD oficial exige
        a assinatura digital; por isso o padrão é ``False``.  Use
        :func:`build_and_sign` para validar o XML já assinado.

    Returns
    -------
    lxml.etree._ElementTree
    """
    info = EVENTOS.get(event_type)
    if not info:
        raise ValueError("Evento não suportado: {}".format(event_type))

    payload = deepcopy(data or {})
    ns = namespace(event_type)
    root = etree.Element("{{{}}}eSocial".format(ns), nsmap={None: ns})
    evt = etree.SubElement(root, "{{{}}}{}".format(ns, info["root"]))

    if event_id is None:
        event_id = payload.pop("@Id", None)
    else:
        payload.pop("@Id", None)
    if event_id is None:
        empregador = payload.get("ideEmpregador")
        if not empregador:
            raise ValueError("Informe event_id ou ideEmpregador para gerar o Id")
        event_id = gerar_id_evento(empregador)
    evt.set("Id", str(event_id))

    for key, value in payload.items():
        _add(evt, key, value, ns)

    tree = etree.ElementTree(root)
    if validate:
        xml.XMLValidate(tree).validate()
    return tree


def build_and_sign(event_type, data, cert_data, event_id=None, validate=True):
    """Monta, assina e valida um evento.  Retorna o ElementTree assinado."""
    tree = build_event(event_type, data, event_id=event_id, validate=False)
    signed = xml.sign(tree, cert_data)
    if validate:
        xml.XMLValidate(signed).validate()
    return signed


def build_payload(event_type, ide_evento, empregador, vinculo, **fields):
    """Helper para montar o dicionário do evento na ordem correta.

    A ordem dos campos é a ordem do XSD: ideEvento, ideEmpregador, ideVinculo
    e, por fim, os campos específicos do evento.
    """
    if event_type not in EVENTOS:
        raise ValueError("Evento não suportado: {}".format(event_type))
    payload = {
        "ideEvento": ide_evento,
        "ideEmpregador": empregador,
        "ideVinculo": vinculo,
    }
    payload.update(fields)
    return payload
