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
import os

from esocial import xml
from esocial.events import build_and_sign, build_event, gerar_id_evento
from esocial.templates import s2210, s2220, s2240, s2299
from esocial.utils import pkcs12_data

from esocial.tests import here, ws_factory


EMPREGADOR = {"tpInsc": 1, "nrInsc": "12345678901234"}
CPF = "12345678901"


def _cert():
    return pkcs12_data(
        cert_file=os.path.join(here, "certs", "libesocial-cert-test.pfx"),
        password="cert@test",
    )


def test_gerar_id_evento():
    event_id = gerar_id_evento(EMPREGADOR, when="2026-12-01T10:20:30", seq=1)
    assert event_id == "ID1123456780000002026120110203000001"


def test_build_s2220():
    tree = s2220(
        empregador=EMPREGADOR,
        cpf_trab=CPF,
        matricula="123456",
        tp_exame_ocup="1",
        aso={
            "dtAso": "2026-12-01",
            "resAso": "1",
            "exame": [
                {"dtExm": "2026-11-30", "procRealizado": "0101", "ordExame": "1"}
            ],
            "medico": {"nmMed": "Medico Exemplo", "nrCRM": "12345", "ufCRM": "SP"},
        },
    )
    xml.XMLValidate(xml.sign(tree, _cert())).validate()
    signed = build_and_sign(
        "S-2220",
        {
            "ideEvento": {
                "indRetif": 1,
                "tpAmb": 2,
                "procEmi": 1,
                "verProc": "NRCore 1.0",
            },
            "ideEmpregador": EMPREGADOR,
            "ideVinculo": {"cpfTrab": CPF, "matricula": "123456"},
            "exMedOcup": {
                "tpExameOcup": "1",
                "aso": {
                    "dtAso": "2026-12-01",
                    "resAso": "1",
                    "exame": [
                        {"dtExm": "2026-11-30", "procRealizado": "0101", "ordExame": "1"}
                    ],
                    "medico": {"nmMed": "Medico Exemplo", "nrCRM": "12345", "ufCRM": "SP"},
                },
            },
        },
        _cert(),
    )
    xml.XMLValidate(signed).validate()


def test_build_s2240():
    tree = s2240(
        empregador=EMPREGADOR,
        cpf_trab=CPF,
        matricula="44",
        dt_ini_condicao="2026-12-01",
        dsc_ativ_des="Atividades administrativas em ambiente de escritório.",
        info_amb={
            "localAmb": "1",
            "dscSetor": "Administrativo",
            "tpInsc": "1",
            "nrInsc": "12345678901234",
        },
        ag_noc={
            "codAgNoc": "01.18.001",
            "dscAgNoc": "Poeira",
            "tpAval": "1",
            "intConc": "12.0",
            "limTol": "29.3",
            "unMed": "16",
            "tecMedicao": "Não aplicável",
            "epcEpi": {"utilizEPC": "0", "utilizEPI": "0"},
        },
        resp_reg={
            "cpfResp": CPF,
            "ideOC": "4",
            "nrOC": "12345-1",
            "ufOC": "SC",
        },
    )
    xml.XMLValidate(xml.sign(tree, _cert())).validate()


def test_build_s2210():
    tree = s2210(
        empregador=EMPREGADOR,
        cpf_trab=CPF,
        matricula="123456",
        cat={
            "dtAcid": "2026-12-01",
            "tpAcid": "1",
            "hrAcid": "1030",
            "tpCat": "1",
            "indCatObito": "N",
            "indComunPolicia": "N",
            "codSitGeradora": "000000001",
            "iniciatCAT": "1",
            "localAcidente": {
                "tpLocal": "1",
                "dscLograd": "Rua Exemplo",
                "nrLograd": "100",
                "bairro": "Centro",
                "codMunic": "3550308",
                "uf": "SP",
            },
            "parteAtingida": {"codParteAting": "000000001", "lateralidade": "1"},
            "agenteCausador": {"codAgntCausador": "000000001"},
            "atestado": {
                "dtAtendimento": "2026-12-01",
                "hrAtendimento": "1030",
                "indInternacao": "N",
                "durTrat": "1",
                "indAfast": "N",
                "dscLesao": "000000001",
                "codCID": "S000",
                "emitente": {
                    "nmEmit": "Medico Exemplo",
                    "ideOC": "1",
                    "nrOC": "12345",
                    "ufOC": "SP",
                },
            },
        },
    )
    xml.XMLValidate(xml.sign(tree, _cert())).validate()


def test_build_s2299():
    tree = s2299(
        empregador=EMPREGADOR,
        cpf_trab=CPF,
        matricula="123456",
        info_deslig={
            "mtvDeslig": "01",
            "dtDeslig": "2026-12-01",
            "indPagtoAPI": "N",
        },
    )
    xml.XMLValidate(xml.sign(tree, _cert())).validate()


def test_add_presigned_event():
    ws = ws_factory()
    evt = xml.load_fromfile(os.path.join(here, "xml", "S-2220-vS-1.3.xml"))
    event_id, event_signed = ws.add_event(evt, sign=False)
    assert event_id == "ID1234567890123456789012345678901234"
    assert len(ws.batch) == 1
    batch = ws._make_send_envelop(1)
    ws.validate_envelop("send", batch)


def test_build_with_generated_id():
    data = {
        "ideEvento": {
            "indRetif": 1,
            "tpAmb": 2,
            "procEmi": 1,
            "verProc": "NRCore 1.0",
        },
        "ideEmpregador": EMPREGADOR,
        "ideVinculo": {"cpfTrab": CPF, "matricula": "123456"},
        "infoDeslig": {
            "mtvDeslig": "01",
            "dtDeslig": "2026-12-01",
            "indPagtoAPI": "N",
        },
    }
    tree = build_event("S-2299", data)
    event_id = tree.getroot()[0].get("Id")
    assert event_id.startswith("ID1")
    assert len(event_id) == 36
