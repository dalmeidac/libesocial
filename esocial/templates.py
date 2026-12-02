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
"""Templates de alto nível para os eventos SST do NRCore.

Os templates apenas montam o dicionário na ordem do leiaute e delegam a
geração/validação para :func:`esocial.events.build_event`.
"""

from collections import OrderedDict

from esocial.events import build_event


def default_ide_evento(
    event_type="S-2220",
    tp_amb=2,
    ind_retif=1,
    nr_recibo=None,
    proc_emi=1,
    ver_proc="NRCore 1.0",
    ind_guia=None,
):
    """ideEvento com os campos na ordem do XSD."""
    ide = OrderedDict()
    ide["indRetif"] = ind_retif
    if nr_recibo:
        ide["nrRecibo"] = nr_recibo
    if event_type == "S-2299" and ind_guia is not None:
        ide["indGuia"] = ind_guia
    ide["tpAmb"] = tp_amb
    ide["procEmi"] = proc_emi
    ide["verProc"] = ver_proc
    return dict(ide)


def default_ide_vinculo(cpf_trab, matricula=None, cod_categ=None):
    ide = OrderedDict()
    ide["cpfTrab"] = cpf_trab
    if matricula is not None:
        ide["matricula"] = matricula
    if cod_categ is not None:
        ide["codCateg"] = cod_categ
    return dict(ide)


def _as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def s2220(
    *,
    empregador,
    cpf_trab,
    tp_exame_ocup,
    aso,
    matricula=None,
    cod_categ=None,
    resp_monit=None,
    ide_evento=None,
    event_id=None,
    validate=False
):
    """Monta o S-2220 (Monitoramento da Saúde do Trabalhador).

    ``aso`` deve conter ``dtAso``, ``resAso``, ``exame`` (lista) e ``medico``.
    """
    payload = OrderedDict()
    payload["ideEvento"] = ide_evento or default_ide_evento("S-2220")
    payload["ideEmpregador"] = empregador
    payload["ideVinculo"] = default_ide_vinculo(cpf_trab, matricula, cod_categ)

    ex_med = OrderedDict()
    ex_med["tpExameOcup"] = tp_exame_ocup
    ex_med["aso"] = aso
    if resp_monit:
        ex_med["respMonit"] = resp_monit
    payload["exMedOcup"] = dict(ex_med)

    return build_event("S-2220", dict(payload), event_id=event_id, validate=validate)


def s2240(
    *,
    empregador,
    cpf_trab,
    dt_ini_condicao,
    info_amb,
    dsc_ativ_des,
    ag_noc,
    resp_reg,
    matricula=None,
    cod_categ=None,
    dt_fim_condicao=None,
    obs=None,
    ide_evento=None,
    event_id=None,
    validate=False
):
    """Monta o S-2240 (Condições Ambientais do Trabalho)."""
    payload = OrderedDict()
    payload["ideEvento"] = ide_evento or default_ide_evento("S-2240")
    payload["ideEmpregador"] = empregador
    payload["ideVinculo"] = default_ide_vinculo(cpf_trab, matricula, cod_categ)

    info = OrderedDict()
    info["dtIniCondicao"] = dt_ini_condicao
    if dt_fim_condicao:
        info["dtFimCondicao"] = dt_fim_condicao
    info["infoAmb"] = _as_list(info_amb)
    info["infoAtiv"] = {"dscAtivDes": dsc_ativ_des}
    info["agNoc"] = _as_list(ag_noc)
    info["respReg"] = _as_list(resp_reg)
    if obs:
        info["obs"] = obs
    payload["infoExpRisco"] = dict(info)

    return build_event("S-2240", dict(payload), event_id=event_id, validate=validate)


def s2210(
    *,
    empregador,
    cpf_trab,
    cat,
    matricula=None,
    cod_categ=None,
    ide_evento=None,
    event_id=None,
    validate=False
):
    """Monta o S-2210 (CAT).

    ``cat`` deve conter os campos do grupo ``cat`` na ordem do XSD:
    dtAcid, tpAcid, tpCat, indCatObito, indComunPolicia, codSitGeradora,
    iniciatCAT, localAcidente, parteAtingida, agenteCausador, atestado.
    """
    payload = OrderedDict()
    payload["ideEvento"] = ide_evento or default_ide_evento("S-2210")
    payload["ideEmpregador"] = empregador
    payload["ideVinculo"] = default_ide_vinculo(cpf_trab, matricula, cod_categ)
    payload["cat"] = cat
    return build_event("S-2210", dict(payload), event_id=event_id, validate=validate)


def s2299(
    *,
    empregador,
    cpf_trab,
    matricula,
    info_deslig,
    cod_categ=None,
    ide_evento=None,
    event_id=None,
    validate=False
):
    """Monta o S-2299 (Desligamento).

    ``info_deslig`` deve conter ao menos ``mtvDeslig``, ``dtDeslig`` e
    ``indPagtoAPI``, na ordem do XSD.
    """
    payload = OrderedDict()
    payload["ideEvento"] = ide_evento or default_ide_evento("S-2299")
    payload["ideEmpregador"] = empregador
    payload["ideVinculo"] = default_ide_vinculo(cpf_trab, matricula, cod_categ)
    payload["infoDeslig"] = info_deslig
    return build_event("S-2299", dict(payload), event_id=event_id, validate=validate)
