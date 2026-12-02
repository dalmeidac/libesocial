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
"""CLI da LIBeSocial.

Exemplos::

    python -m esocial.cli validate evento.xml
    python -m esocial.cli sign evento.xml --pfx cert.pfx --password senha --out assinado.xml
    python -m esocial.cli build S-2220 --data dados.json --out evento.xml
    python -m esocial.cli send --pfx cert.pfx --password senha \
        --employer-tp 1 --employer-nr 12345678000199 --event evento.xml --target tests
    python -m esocial.cli retrieve --protocol 1.2.2026... --target tests
"""

import argparse
import json
import os
import sys

from esocial import __version__, xml
from esocial.client import WSClient
from esocial.events import EVENTOS, build_event
from esocial.utils import pkcs12_data


def _read_json(path):
    with open(path, "r", encoding="utf-8-sig") as fp:
        return json.load(fp)


def _write_tree(tree, path):
    tree.write(path, xml_declaration=False, encoding="utf-8", pretty_print=True)


def cmd_validate(args):
    tree = xml.load_fromfile(args.file)
    validator = xml.XMLValidate(tree)
    if validator.isvalid():
        print("XML válido para o leiaute {}".format(__import__("esocial").__esocial_version__))
        return 0
    for error in validator.last_errors:
        print("linha {}: {}".format(error.line, error.message), file=sys.stderr)
    return 1


def cmd_sign(args):
    tree = xml.load_fromfile(args.file)
    cert = pkcs12_data(args.pfx, args.password)
    signed = xml.sign(tree, cert)
    if args.validate:
        xml.XMLValidate(signed).validate()
    _write_tree(signed, args.out)
    print("XML assinado: {}".format(args.out))
    return 0


def cmd_build(args):
    if args.event not in EVENTOS:
        print("Evento não suportado: {}".format(args.event), file=sys.stderr)
        return 2
    data = _read_json(args.data)
    tree = build_event(args.event, data, event_id=args.event_id, validate=False)
    _write_tree(tree, args.out)
    print("XML gerado: {}".format(args.out))
    return 0


def _client(args):
    employer = {"tpInsc": args.employer_tp, "nrInsc": args.employer_nr}
    sender = None
    if args.sender_tp and args.sender_nr:
        sender = {"tpInsc": args.sender_tp, "nrInsc": args.sender_nr}
    return WSClient(
        pfx_file=args.pfx,
        pfx_passw=args.password,
        employer_id=employer,
        sender_id=sender,
        target=args.target,
    )


def cmd_send(args):
    ws = _client(args)
    tree = xml.load_fromfile(args.event)
    if args.validate:
        xml.XMLValidate(xml.sign(tree, ws.cert_data)).validate()
    ws.add_event(tree, gen_event_id=args.gen_event_id)
    result, batch = ws.send(group_id=args.group)
    if args.save_batch:
        _write_tree(batch, args.save_batch)
    decoded = xml.decode_response(result)
    print(json.dumps(decoded.toDict(), indent=2, ensure_ascii=False))
    return 0


def cmd_retrieve(args):
    ws = _client(args)
    result = ws.retrieve(args.protocol)
    decoded = xml.decode_response(result)
    print(json.dumps(decoded.toDict(), indent=2, ensure_ascii=False))
    return 0


def build_parser():
    parser = argparse.ArgumentParser(description="LIBeSocial - eSocial S-1.3")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="Valida um XML contra o XSD do eSocial")
    p.add_argument("file")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("sign", help="Assina um XML com certificado A1")
    p.add_argument("file")
    p.add_argument("--pfx", required=True)
    p.add_argument("--password", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--validate", action="store_true")
    p.set_defaults(func=cmd_sign)

    p = sub.add_parser("build", help="Monta o XML de um evento a partir de JSON")
    p.add_argument("event", choices=sorted(EVENTOS))
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--event-id")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("send", help="Envia um lote com um evento")
    p.add_argument("--pfx", required=True)
    p.add_argument("--password", required=True)
    p.add_argument("--event", required=True)
    p.add_argument("--employer-tp", default="1")
    p.add_argument("--employer-nr", required=True)
    p.add_argument("--sender-tp")
    p.add_argument("--sender-nr")
    p.add_argument("--target", default="tests", choices=["tests", "production", "1", "2"])
    p.add_argument("--group", default=1, type=int)
    p.add_argument("--gen-event-id", action="store_true")
    p.add_argument("--validate", action="store_true")
    p.add_argument("--save-batch")
    p.set_defaults(func=cmd_send)

    p = sub.add_parser("retrieve", help="Consulta o processamento de um lote")
    p.add_argument("--protocol", required=True)
    p.add_argument("--pfx")
    p.add_argument("--password")
    p.add_argument("--employer-tp", default="1")
    p.add_argument("--employer-nr", default="00000000000000")
    p.add_argument("--sender-tp")
    p.add_argument("--sender-nr")
    p.add_argument("--target", default="tests", choices=["tests", "production", "1", "2"])
    p.set_defaults(func=cmd_retrieve)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
