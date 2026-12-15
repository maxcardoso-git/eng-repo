#!/usr/bin/env python3
"""Gera CSVs sinteticos com o layout da Vivo para desenvolver sem a base real. Dados ficticios, sem pessoa real.
Uso: python scripts/gerar_amostra.py [--ordens 20000] [--estresse] [--seed 7]
Saida: scripts/amostra/bi.csv e scripts/amostra/eventos.csv (importar com sintetica=true).
--estresse injeta os defeitos do dicionario (secao D): datas invertidas, duplicados, NULL, MAIS DE 5, LAT sem decimal."""
import argparse, csv, datetime as dt, os, random

CLUSTERS = [("(SP) SAO PAULO CAPITAL", "SP", "SÃO PAULO", "SAO PAULO"), ("(SP) CAMPINAS", "SP", "SÃO PAULO", "CAMPINAS"),
            ("(RJ) RIO DE JANEIRO", "RJ", "RIO", "RIO DE JANEIRO"), ("(BA) SALVADOR", "BA", "NORDESTE", "SALVADOR"),
            ("(CE) FORTALEZA", "CE", "NORDESTE", "FORTALEZA"), ("(MG) UBERLÂNDIA", "MG", "MINAS GERAIS", "UBERLANDIA")]
PARCEIROS = ["CSS", "CORREIOS PAP", "EU ENTREGO", "RL", "TOTAL EXPRESS", "MOTTU"]
MOTIVOS = ["Cliente Ausente", "Dados do endereço insuficiente/ incorretos", "Agenda não cumprida", "Cliente recusou", "INSUCESSO NÃO FINALIZADOR"]
HDR_BI = ["ORDEM DESCONEXÃO", "DATA_DESCONEXAO", "DATA_ENVIO_MOTOR", "DATA_DESPACHO", "DATA_COLETA", "DATA_DEVOLUCAO_CD", "CLUSTER",
          "SITUACAO_CLIENTE", "ORIGEM_DESCONEXAO", "STATUS_RETENCAO", "TIPO_RETENCAO", "CANAL_RETENCAO", "STATUS_COLETA",
          "STATUS_ULTIMA_VISITA", "PARCEIRO_INICIAL", "PARCEIRO_FINAL", "PARCEIRO_COLETA", "TIPO_MATERIAL", "DT_ULT_OCORRENCIA",
          "SITUACAO_AGENDAMENTO", "COLETADO", "EMPRESA_AGENDADORA", "TELEFONE_CELULAR", "RUA", "NUMERO", "COMPLEMENTO", "BAIRRO",
          "BLOCO", "CIDADE", "UF", "CEP", "REGIONAL", "AGENDA_CUMPRIDA", "DATA_ULT_DESP",
          "DATA_VIS1", "EMPRESA_VIS1", "STATUS_COLETA_VIS1", "DATA_VIS2", "EMPRESA_VIS2", "STATUS_COLETA_VIS2",
          "DATA_VIS3", "EMPRESA_VIS3", "STATUS_COLETA_VIS3", "DATA_VIS_M3", "EMPRESA_VIS_M3", "STATUS_COLETA_VIS_M3",
          "AGING_DESCONEXAO_ENVIO_MOTOR", "AGING_DESPACHO_VIS1", "AGING_COLETA_DEVOLUCAO_CD", "QTDE_CONTATO_CLIENTE",
          "STATUS_ALOCACAO", "STATUS_REALOCACAO", "COBERTURA_PAP_DESPACHADO", "QTDE_VISITA", "QTDE_TOT_VISITA", "ORDEM_AGENDAVEL",
          "QTDE_WIFI6", "QTDE_IPTV", "QTDE_IPTV4", "QTDE_HGU", "QTDE_NI", "QTDE_EQUIP", "PRAZO_CUMPRIDO", "SLA_VISITA", "SAFRA",
          "PARCEIRO_ULT_AGENDAMENTO", "DATA_ULT_AGENDAMENTO", "FLAG_AGENDADO_DEMANDA"]
HDR_EV = ["ID", "MACROETAPA", "TIPO_ORDEM", "ORDEM", "DATA_EVENTO", "EVENTO", "STATUS", "AGENTE", "ORIGEM", "ANOMES", "DATA_INPUT",
          "DATA_CADASTRO", "RETORNO_IOP_COMPLETO", "TIPO_DESPACHO", "DATA_CADASTRO_COMPUTED_DATE", "DATA_CADASTRO_DATE"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordens", type=int, default=20000)
    ap.add_argument("--estresse", action="store_true")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amostra")
    os.makedirs(pasta, exist_ok=True)
    bi, ev = [], []
    eid = 70000000
    for i in range(a.ordens):
        oid = f"{7220000000 + i}-NX"
        c = rnd.choice(CLUSTERS)
        desc = dt.date(2025, 1, 1) + dt.timedelta(days=rnd.randrange(365))
        legado = 0 if rnd.random() < 0.7 else rnd.randrange(1, 20)
        motor = desc + dt.timedelta(days=legado)
        despacho = motor + dt.timedelta(days=rnd.randrange(0, 5))
        inad = rnd.random() < 0.42
        p0 = rnd.choice(PARCEIROS)
        nvis = rnd.choices([0, 1, 2, 3, 4, 6, 9], weights=[12, 30, 24, 16, 9, 6, 3])[0]
        contatos = rnd.choices([0, 1, 2, 3, 5], weights=[17, 33, 28, 15, 7])[0]
        coletado = nvis > 0 and rnd.random() < (0.72 if contatos > 0 else 0.45)
        visitas = []
        d = despacho
        for k in range(nvis):
            d = d + dt.timedelta(days=rnd.randrange(2, 25))
            p = p0 if k < 2 or rnd.random() < 0.6 else rnd.choice(PARCEIROS)
            ultima = k == nvis - 1
            st = "Coletado" if (coletado and ultima) else rnd.choice(MOTIVOS)
            visitas.append((d, p, st))
        pf = visitas[-1][1] if visitas else p0
        dcol = visitas[-1][0] if coletado else None
        dcd = dcol + dt.timedelta(days=rnd.randrange(1, 15)) if dcol else None
        ap_ = rnd.random() < 0.45
        qv = str(nvis)
        if a.estresse and nvis > 5: qv = "MAIS DE 5"
        nulo = "NULL" if a.estresse else ""
        row = {h: nulo for h in HDR_BI}
        row.update({"ORDEM DESCONEXÃO": oid, "DATA_DESCONEXAO": desc, "DATA_ENVIO_MOTOR": motor, "DATA_DESPACHO": despacho,
                    "DATA_COLETA": dcol or nulo, "DATA_DEVOLUCAO_CD": dcd or nulo, "CLUSTER": c[0],
                    "SITUACAO_CLIENTE": "INADIMPLENTE" if inad else "ADIMPLENTE", "ORIGEM_DESCONEXAO": "NEXT" if legado == 0 else "LEGADO",
                    "STATUS_RETENCAO": "NÃO RETIDO", "STATUS_COLETA": "COLETADO" if coletado else "NÃO COLETADO",
                    "STATUS_ULTIMA_VISITA": visitas[-1][2] if visitas else "NÃO VISITADO", "PARCEIRO_INICIAL": p0, "PARCEIRO_FINAL": pf,
                    "PARCEIRO_COLETA": pf if coletado else nulo, "TIPO_MATERIAL": rnd.choice(["PREMIUM", "WIFI 6", "IPTV"]),
                    "DT_ULT_OCORRENCIA": visitas[-1][0] if visitas else despacho,
                    "SITUACAO_AGENDAMENTO": "AGENDADO" if rnd.random() < 0.35 else "SURPRESA", "COLETADO": "SIM" if coletado else "NÃO",
                    "EMPRESA_AGENDADORA": "AURA" if contatos else "NI", "TELEFONE_CELULAR": f"{rnd.randrange(11,99)}9{rnd.randrange(1000,9999)}XXXX",
                    "RUA": f"RUA FICTICIA {rnd.randrange(1,999)}", "NUMERO": "XXX", "COMPLEMENTO": f"AP {rnd.randrange(1,900)}" if ap_ else ("CS CASA" if rnd.random() < 0.5 else nulo),
                    "BAIRRO": "CENTRO", "BLOCO": f"BLOCO {rnd.randrange(1,9)}" if ap_ and rnd.random() < 0.4 else nulo,
                    "CIDADE": c[3], "UF": c[1], "CEP": rnd.randrange(10000000, 99999999), "REGIONAL": c[2],
                    "AGENDA_CUMPRIDA": rnd.choice(["SIM", "NÃO"]), "DATA_ULT_DESP": despacho,
                    "AGING_DESCONEXAO_ENVIO_MOTOR": legado, "AGING_DESPACHO_VIS1": (visitas[0][0] - despacho).days if visitas else nulo,
                    "AGING_COLETA_DEVOLUCAO_CD": (dcd - dcol).days if dcd else nulo, "QTDE_CONTATO_CLIENTE": contatos,
                    "STATUS_ALOCACAO": "ALOCADO", "STATUS_REALOCACAO": "REALOCADA" if pf != p0 else "NÃO REALOCADA",
                    "COBERTURA_PAP_DESPACHADO": rnd.choice(["SIM", "NÃO", nulo]), "QTDE_VISITA": qv, "QTDE_TOT_VISITA": nvis,
                    "ORDEM_AGENDAVEL": "SIM" if rnd.random() < 0.6 else "NÃO", "QTDE_HGU": 1, "QTDE_EQUIP": 1 + (1 if rnd.random() < 0.15 else 0),
                    "QTDE_WIFI6": 0, "QTDE_IPTV": 1 if rnd.random() < 0.15 else 0, "QTDE_IPTV4": 0, "QTDE_NI": 0,
                    "PRAZO_CUMPRIDO": "SIM" if rnd.random() < 0.7 else "NÃO", "SLA_VISITA": "VISITA DENTRO DO PRAZO",
                    "SAFRA": "Safra" if a.estresse else desc.strftime("%Y%m"), "PARCEIRO_ULT_AGENDAMENTO": p0,
                    "FLAG_AGENDADO_DEMANDA": "SIM" if rnd.random() < 0.2 else "NÃO"})
        for k, (d, p, st) in enumerate(visitas[:3]):
            row[f"DATA_VIS{k+1}"], row[f"EMPRESA_VIS{k+1}"], row[f"STATUS_COLETA_VIS{k+1}"] = d, p, st
        if nvis > 3:
            row["DATA_VIS_M3"], row["EMPRESA_VIS_M3"], row["STATUS_COLETA_VIS_M3"] = visitas[-1]
        bi.append([row[h] for h in HDR_BI])

        # eventos: jornadas, despachos, visitas
        for j in range(contatos):
            d = motor + dt.timedelta(days=rnd.randrange(0, 20))
            de = d
            if a.estresse and d.day <= 12 and rnd.random() < 0.5:
                de = dt.date(d.year, d.day, d.month)  # dia e mes invertidos de proposito
            eid += 1
            ev.append([eid, "AGENDAMENTO", "ENTRANTE", oid, de, "JORNADA AURA",
                       rnd.choice(["UPLOAD NO AURA CONCLUÍDO", "NÃO AGENDADO - CONTATO NÃO RESPONSIVO", "AGENDADO"]),
                       "IOP", "LogOrdens", d.strftime("%Y%m"), f"{d} 17:15:22.000", d, "NULL", "NULL", d, d])
        eid += 1
        js = ("{'results': 'OK', 'error': None, 'payload': {'pedido': {'itens': [{'produtos': [{'descricao': 'HGU', 'numeroDeSerie': '%012X', 'tipoProduto': 'HGU'}], "
              "'frete': {'transportadora': {'id': '%d', 'nome': '%s', 'prazoDiasUteis': 7, 'motivoDevolucao': '%s'}}}], "
              "'infosAdicionais': {'portabilidade': %s, 'segmentoCliente': '', 'adimplente': %s}}}}"
              % (rnd.randrange(16**12), PARCEIROS.index(p0) + 1, p0, "Inadimplente" if inad else "Cancelamento", "True" if rnd.random() < 0.25 else "False", "False" if inad else "True"))
        ev.append([eid, "Alocacao/Despacho", "ENTRANTE", oid, despacho, f"Despacho para {PARCEIROS.index(p0)+1} - {p0}",
                   "DESPACHO ACEITO, AGUARDANDO PROGRAMACAO DE VISITA", "IOP", "LogOrdens", despacho.strftime("%Y%m"),
                   f"{despacho} 15:56:00.000", despacho, js, "Automático", despacho, despacho])
        for (d, p, st) in visitas:
            eid += 1
            linha = [eid, "Coleta", "Coleta", oid, d, "Visita Realizada", st.lower(), "IOP", "Toutbox", d.strftime("%Y%m"),
                     f"{d} 14:18:56.000", d, "NULL", "NULL", d, d]
            ev.append(linha)
            if a.estresse and rnd.random() < 0.15:
                eid += 1; ev.append([eid] + linha[1:])   # duplicado de proposito
        if a.estresse and rnd.random() < 0.05:
            eid += 1
            ev.append([eid, "Alocacao/Despacho", "ENTRANTE", oid, despacho + dt.timedelta(days=40), f"Despacho para 4 - {rnd.choice(PARCEIROS)}",
                       "DESPACHO NAO PODE SER REALIZADO, ORDEM JA FOI DESPACHADA ANTERIORMENTE PARA O OPL", "IOP", "LogOrdens",
                       despacho.strftime("%Y%m"), f"{despacho + dt.timedelta(days=40)} 13:21:00.000", despacho, "{'results': 'ERR', 'error': 'Objeto ja existe', 'payload': None}", "Automático", despacho, despacho])

    for nome, hdr, linhas in (("bi.csv", HDR_BI, bi), ("eventos.csv", HDR_EV, ev)):
        with open(os.path.join(pasta, nome), "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(hdr)
            for r in linhas: w.writerow(["" if v is None else v for v in r])
        print(nome, len(linhas), "linhas")


if __name__ == "__main__":
    main()
