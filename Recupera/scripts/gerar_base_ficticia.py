#!/usr/bin/env python3
"""Base ficticia da POC Recupera+ no layout recebido da Vivo. Nenhum campo novo: so os valores sao gerados.

Uso:  python scripts/gerar_base_ficticia.py [--ordens 12000] [--seed 11] [--ref 2026-11-30] [--posicoes 2026-10-31,2026-11-07]
Saida (pasta scripts/base_ficticia/), CSV com ponto e virgula e UTF-8:
  base_por_ordem.csv   97 colunas, ordem e nomes do doc 02, secao A
  eventos.csv          16 colunas do log RETORNOS_IOP (doc 02, secao B), para TODAS as ordens
  aura.csv             45 colunas do Mailing Aura (doc 08, secao 2)
  cerca.csv            21 colunas do Relatorio Cerca Eletronica (doc 08, secao 1)

Tudo aqui e inventado: pessoas, telefones, enderecos e resultados. Os padroes de comportamento foram PLANTADOS
para as analises terem o que mostrar (ver docs/13, secao 4). Nao representam a operacao da Vivo.
"""
import argparse, csv, datetime as dt, os, random

HDR = ["ORDEM DESCONEXÃO", "DATA_DESCONEXAO", "DATA_ENVIO_MOTOR", "DATA_ENVIO", "DATA_COLETA", "DATA_DESPACHO", "DATA_DEVOLUCAO_CD",
       "ANOMES_DEVOLUCAO", "ANOMES_COLETA", "CLUSTER", "SITUACAO_CLIENTE", "ORIGEM_DESCONEXAO", "TIPO_VISITA", "STATUS_RETENCAO",
       "DATA_RETENCAO_AGENDAMENTO", "TIPO_RETENCAO", "CANAL_RETENCAO", "STATUS_COLETA", "STATUS_VISITA", "STATUS_ULTIMA_VISITA",
       "PARCEIRO_INICIAL", "PARCEIRO_FINAL", "PARCEIRO_COLETA", "TMA", "RETIDO_CORREIOS_LOJA", "TIPO_MATERIAL", "STATUS_ATEMPORAL",
       "STATUS_COLETA_PADRAO", "DT_ULT_OCORRENCIA", "SITUACAO_AGENDAMENTO", "STATUS_VISITA_PADRAO", "DT_ULT_OCORRENCIA_VIS",
       "COLETADO", "EMPRESA_AGENDADORA", "QTD_MATERIAL", "TELEFONE_CELULAR", "RUA", "NUMERO", "COMPLEMENTO", "BAIRRO", "BLOCO",
       "CIDADE", "UF", "CEP", "REGIONAL", "ZONA", "VISITADO", "DATA_VISITA", "AGENDA_CUMPRIDA", "DATA_ULT_DESP",
       "SITUACAO_AGENDAMENTO_ULT_DESP", "DATA_VIS1", "EMPRESA_VIS1", "STATUS_COLETA_VIS1", "DATA_VIS2", "EMPRESA_VIS2",
       "STATUS_COLETA_VIS2", "DATA_VIS3", "EMPRESA_VIS3", "STATUS_COLETA_VIS3", "DATA_VIS_M3", "EMPRESA_VIS_M3",
       "STATUS_COLETA_VIS_M3", "AGING_DESCONEXAO_ENVIO_MOTOR", "AGING_ENVIO_MOTOR_DESPACHO", "AGING_DESPACHO_VIS1",
       "AGING_VIS1_VIS2", "AGING_VIS2_VIS3", "AGING_VIS3_ULT_VIS", "AGING_DESPACHO_COLETA", "AGING_DATA_VIS1_COLETA",
       "AGING_COLETA_DEVOLUCAO_CD", "AGING_DESCONEXAO_DESPACHO", "AGING_DESPACHO_VIS2", "AGING_DESPACHO_VIS3", "DETALHE_RETIDO",
       "QTDE_CONTATO_CLIENTE", "STATUS_ALOCACAO", "STATUS_REALOCACAO", "DATA_AGENDADA_DEMANDA", "TIPO_LOGIN",
       "COBERTURA_PAP_DESPACHADO", "QTDE_VISITA", "QTDE_TOT_VISITA", "ORDEM_AGENDAVEL", "QTDE_WIFI6", "QTDE_IPTV", "QTDE_IPTV4",
       "QTDE_HGU", "QTDE_NI", "QTDE_EQUIP", "PRAZO_CUMPRIDO", "SLA_VISITA", "SAFRA", "PARCEIRO_ULT_AGENDAMENTO",
       "DATA_ULT_AGENDAMENTO", "FLAG_AGENDADO_DEMANDA"]
assert len(HDR) == 97 and len(set(HDR)) == 97

HDR_EV = ["ID", "MACROETAPA", "TIPO_ORDEM", "ORDEM", "DATA_EVENTO", "EVENTO", "STATUS", "AGENTE", "ORIGEM", "ANOMES", "DATA_INPUT",
          "DATA_CADASTRO", "RETORNO_IOP_COMPLETO", "TIPO_DESPACHO", "DATA_CADASTRO_COMPUTED_DATE", "DATA_CADASTRO_DATE"]
HDR_AURA = ["telefone recebido", "telefone válido", "status", "Data de envio", "phone", "status_cliente", "nome", "logradouro",
            "numero", "complemento", "bairro", "cidade", "cep", "estado", "opcao_1", "opcao_2", "opcao_3", "opcao_4", "opcao_5",
            "opcao_6", "empresa", "ordem", "veio_silencio", "data_selecionada", "novo_logradouro", "novo_numero",
            "novo_complemento", "novo_bairro", "novo_cidade", "novo_estado", "novo_cep", "ponto_referencia", "inadimplente",
            "email", "email_alterado", "dest_nome", "dest_logradouro", "dest_numero", "dest_bairro", "dest_cidade", "dest_estado",
            "dest_cep", "dest_email", "codigo_postagem", "erro_validacao"]
assert len(HDR_AURA) == 45
HDR_CERCA = ["Número Pedido", "Código Rastreio", "Transportadora", "ID Transportadora", "Tipo Pedido", "Pedido Marketplace",
             "Pedido ERP", "Última Ocorrência", "Data Ocorrência", "Hora Ocorrência", "Latitude Ocorrência",
             "Longitude Ocorrência", "Latitude Destino", "Longitude Destino", "Distância (metros)", "Raio Configurado (metros)",
             "Status", "Foi Insucesso", "Endereço Completo", "Data Processamento", "Hora Processamento"]
assert len(HDR_CERCA) == 21

# cluster, UF, regional, cidade, capital?, latitude e longitude de referencia
CLUSTERS = [("(SP) SAO PAULO CAPITAL", "SP", "SÃO PAULO", "SAO PAULO", True, -23.55, -46.63),
            ("(SP) CAMPINAS", "SP", "SÃO PAULO", "CAMPINAS", False, -22.91, -47.06),
            ("(RJ) RIO DE JANEIRO", "RJ", "RIO", "RIO DE JANEIRO", True, -22.91, -43.17),
            ("(BA) SALVADOR", "BA", "NORDESTE", "SALVADOR", True, -12.97, -38.50),
            ("(CE) FORTALEZA", "CE", "NORDESTE", "FORTALEZA", True, -3.73, -38.52),
            ("(MG) UBERLÂNDIA", "MG", "MINAS GERAIS", "UBERLANDIA", False, -18.91, -48.27)]
# Parceiros porta a porta da janela regular: nome na base por ordem, nome e id na Toolbox.
# Ids 72, 80 e 98 sao os vistos nos arquivos da Vivo; 901 a 903 sao FICTICIOS (o de-para real esta pendente).
PAP = [("CSS", "CSS Solutions", 72), ("REINTEGRA", "Reintegra", 80), ("EU ENTREGO", "Eu Entrego - Coletas", 98),
       ("CORREIOS PAP", "CORREIOS PAP", 901), ("MOTTU", "MOTTU", 902)]
# Parceiros tratados como especializados (fase de backlog). A base da Vivo NAO informa o tipo do parceiro:
# esta classificacao e ficticia e vira de-para editavel na aplicacao.
ESPEC = [("RL", "RL", 903), ("TOTAL EXPRESS", "TOTAL EXPRESS", 904)]
AUSENTE, ENDERECO, RECUSA, COLETOU = ("Cliente Ausente", "Dados do endereço insuficiente/ incorretos",
                                      "Cliente recusa entrega de equipamento", "Material coletado pelo técnico")
NULO = "NULL"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ordens", type=int, default=12000)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--ref", default="2026-11-30", help="data de corte da base")
    ap.add_argument("--posicoes", default="", help="datas anteriores ao corte, separadas por virgula: gera a MESMA base como ela estaria em cada data (cargas em sequencia)")
    a = ap.parse_args()
    R = random.Random(a.seed)
    REF = dt.date.fromisoformat(a.ref)
    INI = dt.date(2024, 7, 1)
    span = (REF - dt.timedelta(days=5) - INI).days
    # qualidade ficticia do parceiro por cluster (fator sobre a chance de coleta)
    qual = {(c[0], p[0]): R.choice([0.85, 0.95, 1.0, 1.05, 1.15]) for c in CLUSTERS for p in PAP + ESPEC}
    PARC_ATIPICO, CLU_ATIPICO = "MOTTU", "(RJ) RIO DE JANEIRO"   # padrao plantado do ponto 9
    qual[(CLU_ATIPICO, PARC_ATIPICO)] = 0.8

    POS = sorted(dt.date.fromisoformat(x) for x in a.posicoes.split(",") if x.strip())
    assert all(p_ < REF for p_ in POS), "as posicoes devem ser anteriores ao corte (--ref)"
    bi_pos = {p_: [] for p_ in POS}
    bi, ev, aura, cerca = [], [], [], []
    eid = 70000000
    fone_seq = 0

    for i in range(a.ordens):
        oid = f"{7220000000 + i}-NX"
        c = R.choice(CLUSTERS)
        desc = INI + dt.timedelta(days=R.randrange(span))
        inad = R.random() < 0.40
        dom = R.choices(["AP", "CASA", ""], weights=[45, 35, 20])[0]
        fone_valido = R.random() < 0.85
        tem_email = R.random() < 0.40
        fone_seq += 1
        ddd = {"SAO PAULO": 11, "CAMPINAS": 19, "RIO DE JANEIRO": 21, "SALVADOR": 71, "FORTALEZA": 85, "UBERLANDIA": 34}[c[3]]
        fone = f"55{ddd}9{(40000000 + fone_seq * 7919) % 100000000:08d}"   # ficticio, com formato de celular
        motor = desc
        despacho = desc + dt.timedelta(days=R.randrange(0, 3))

        hist = []          # eventos na ordem do tempo: (data, tipo, dados)
        jornadas = []      # (data, status, status_cliente, empresa, data_selecionada)
        visitas = []       # (data, parceiro, resultado)
        agendada = False
        canal = "PAP"
        d_escolha = None   # data da escolha de loja ou Correios
        coleta = None      # (data, parceiro_coleta, via)
        contatos = 0

        # 1. nascimento: adimplente pode nascer agendado (call center, loja); inadimplente nunca
        nasce_ag = (not inad) and R.random() < 0.62
        if nasce_ag:
            agendada = True
        mud = [(desc, canal, agendada, d_escolha)]   # estado ao longo do tempo, para as cargas em sequencia
        # 2. primeira jornada Aura
        if nasce_ag:
            tem_j, atraso = R.random() < 0.80, R.randrange(0, 3)
        else:
            tem_j, atraso = R.random() < 0.90, R.choices([R.randrange(0, 4), R.randrange(4, 10), R.randrange(10, 30)], weights=[55, 25, 20])[0]
        d_j1 = None
        if tem_j:
            d_j1 = desc + dt.timedelta(days=atraso)
            if d_j1 <= REF:
                contatos += 1
                respondeu = fone_valido and R.random() < (0.55 if not inad else 0.30) * (1.0 if atraso < 10 else 0.7)
                if respondeu:
                    esc = R.random()
                    p_loja = 0.28 if dom == "AP" else 0.12
                    if esc < p_loja:
                        canal, d_escolha = "LOJA", d_j1
                        jornadas.append((d_j1, "Cliente agendou coleta", "AGENDADO", "AURA", None))
                    elif esc < p_loja + 0.07:
                        canal, d_escolha = "CORREIOS", d_j1
                        jornadas.append((d_j1, "Cliente agendou coleta", "AGENDADO", "AURA", None))
                    else:
                        agendada = True
                        jornadas.append((d_j1, "Cliente agendou coleta", "AGENDADO", "AURA", d_j1 + dt.timedelta(days=R.randrange(2, 7))))
                else:
                    jornadas.append((d_j1, "Dados de disparo validados corretamente", "ENTRAR EM CONTATO", "AURA", None))
            else:
                d_j1 = None
        if d_j1: mud.append((d_j1, canal, agendada, d_escolha))

        # 3. erro de despacho (ponto 13): trava as visitas ate o redespacho
        erro = R.random() < 0.04
        d_erro = d_redesp = None
        if erro:
            d_erro = despacho
            if R.random() < 0.75:
                d_redesp = d_erro + dt.timedelta(days=R.choice([1, 2, 3, 5, 8, 15, 30, 45]))
                if d_redesp > REF: d_redesp = None
        inicio_visitas = despacho if not erro else d_redesp

        # 4. loja ou Correios escolhidos na primeira jornada
        if canal in ("LOJA", "CORREIOS"):
            p_dev = 0.55 if canal == "LOJA" else 0.62
            if R.random() < p_dev:
                dcol = d_escolha + dt.timedelta(days=R.choices([R.randrange(1, 6), R.randrange(6, 11)], weights=[65, 35])[0])
                if dcol <= REF: coleta = (dcol, "LOJAS" if canal == "LOJA" else "CORREIOS", canal)
            if coleta is None:
                # passou dos 10 dias: a Aura reaborda (regra existente); parte fica sem disparo registrado
                d_re = d_escolha + dt.timedelta(days=10 + R.randrange(0, 4))
                if d_re <= REF and R.random() < 0.70:
                    contatos += 1
                    r = R.random()
                    if r < 0.22:
                        dcol = d_re + dt.timedelta(days=R.randrange(1, 15))
                        if dcol <= REF: coleta = (dcol, "LOJAS" if canal == "LOJA" else "CORREIOS", canal)
                        jornadas.append((d_re, "Cliente agendou coleta", "AGENDADO", "AURA", None))
                    elif r < 0.50:
                        canal, agendada = "PAP", True       # muda para porta a porta
                        inicio_visitas = max(inicio_visitas or d_re, d_re + dt.timedelta(days=2))
                        jornadas.append((d_re, "Cliente agendou coleta", "AGENDADO", "AURA", d_re + dt.timedelta(days=3)))
                        mud.append((d_re, canal, agendada, d_escolha))
                    else:
                        jornadas.append((d_re, "Dados de disparo validados corretamente", "ENTRAR EM CONTATO", "AURA", None))

        # 5. visitas porta a porta
        p0 = R.choice(PAP)
        parc = p0
        realocada_em = None
        if canal == "PAP" and inicio_visitas is not None:
            d = inicio_visitas + dt.timedelta(days=R.randrange(1, 12))
            k, aus_seg, trocou_modal = 0, 0, False
            while d <= REF and coleta is None and k < 9:
                k += 1
                if (d - desc).days / 30.4 >= 7: break      # a janela regular acabou; ver a fase especializada abaixo
                base = 0.36
                base *= 0.78 if inad else 1.22
                base *= 1.30 if agendada else 0.85
                if k == 1 and d_j1 and d_j1 < d: base *= 1.20          # contato antes da primeira visita
                if k == 1 and d_j1 and (d_j1 - desc).days >= 10: base *= 0.80
                if dom == "AP": base *= 0.80
                base *= [1.0, 0.85, 0.65, 0.45, 0.35, 0.3, 0.25, 0.2, 0.2][k - 1]
                if aus_seg >= 2: base *= 0.55
                base *= qual[(c[0], parc[0])]
                if realocada_em == 2: base *= 1.30                       # realocar na segunda tentativa rende mais
                if R.random() < min(base, 0.92):
                    visitas.append((d, parc, COLETOU)); coleta = (d, parc[0], "PAP"); break
                res = R.choices([AUSENTE, ENDERECO, RECUSA], weights=[60, 22, 18])[0]
                visitas.append((d, parc, res))
                aus_seg = aus_seg + 1 if res == AUSENTE else 0
                # insucesso seguido de coleta (ponto 9): plantado no parceiro atipico
                p_isc = 0.22 if (parc[0] == PARC_ATIPICO and c[0] == CLU_ATIPICO) else 0.03
                if R.random() < p_isc:
                    d2 = d + dt.timedelta(days=R.randrange(1, 3))
                    if d2 <= REF:
                        k += 1; visitas.append((d2, parc, COLETOU)); coleta = (d2, parc[0], "PAP"); break
                if R.random() > (0.80 if k < 3 else 0.62): break         # a ordem para de ser tentada
                # nova jornada da Aura apos o insucesso
                d_nj = d + dt.timedelta(days=R.randrange(1, 6))
                if d_nj <= REF and R.random() < 0.55:
                    contatos += 1
                    if fone_valido and R.random() < 0.35:
                        p_troca = 0.45 if dom == "AP" else 0.22
                        if aus_seg >= 2: p_troca += 0.10
                        if R.random() < p_troca:
                            canal, d_escolha, trocou_modal = R.choice(["LOJA", "LOJA", "CORREIOS"]), d_nj, True
                            mud.append((d_nj, canal, agendada, d_escolha))
                            jornadas.append((d_nj, "Cliente agendou coleta", "AGENDADO", "AURA", None))
                            if R.random() < (0.72 if dom == "AP" else 0.56):
                                dcol = d_nj + dt.timedelta(days=R.randrange(1, 12))
                                if dcol <= REF: coleta = (dcol, "LOJAS" if canal == "LOJA" else "CORREIOS", canal)
                            break
                        agendada = True
                        jornadas.append((d_nj, "Cliente agendou coleta", "AGENDADO", "AURA", d_nj + dt.timedelta(days=R.randrange(2, 7))))
                        mud.append((d_nj, canal, agendada, d_escolha))
                    else:
                        jornadas.append((d_nj, "Dados de disparo validados corretamente", "ENTRAR EM CONTATO", "AURA", None))
                if parc in PAP and realocada_em is None and R.random() < 0.28:
                    parc = R.choice([p for p in PAP if p != parc]); realocada_em = k + 1
                d = d + dt.timedelta(days=R.randrange(6, 40))

        # 5b. fase de backlog: parceiro especializado entre o 7o e o 12o mes (ponto 14)
        n_regular = len(visitas)
        if canal == "PAP" and coleta is None and inicio_visitas is not None and (REF - desc).days / 30.4 >= 7 and R.random() < 0.65:
            pe = R.choice(ESPEC)
            d = desc + dt.timedelta(days=R.randrange(214, 260))
            p_esp = {0: 0.34, 1: 0.30, 2: 0.20}.get(n_regular, 0.10) * (0.8 if inad else 1.15)   # rende mais quando o regular tentou pouco
            for _ in range(R.choice([1, 2, 2, 3])):
                if d > REF or (d - desc).days > 365: break
                if R.random() < p_esp:
                    visitas.append((d, pe, COLETOU)); coleta = (d, pe[0], "PAP"); break
                visitas.append((d, pe, R.choices([AUSENTE, ENDERECO, RECUSA], weights=[60, 22, 18])[0]))
                d = d + dt.timedelta(days=R.randrange(15, 45))

        # 6. ordens antigas sem coleta: parte responde "ja devolveu" na Aura (divergencia do ponto 15)
        idade_meses = (REF - desc).days / 30.4
        if coleta is None and idade_meses >= 20 and R.random() < 0.08:
            d_x = min(REF, desc + dt.timedelta(days=R.randrange(400, 600)))
            contatos += 1
            jornadas.append((d_x, "Cliente já devolveu", "JA DEVOLVIDO", "AURA", None))
        jornadas.sort(key=lambda x: x[0])

        # ---------- base por ordem ----------
        nvis = len(visitas)
        col = coleta is not None
        dcol = coleta[0] if col else None
        dcd = dcol + dt.timedelta(days=R.randrange(1, 15)) if col else None
        if dcd and dcd > REF: dcd = None
        retido = col and coleta[2] in ("LOJA", "CORREIOS")
        ult_vis = visitas[-1] if visitas else None
        st_ult = ult_vis[2] if ult_vis else "NÃO VISITADO"
        pf = visitas[-1][1][0] if visitas else p0[0]
        d_ult_oc = max([x for x in [despacho, dcol, ult_vis[0] if ult_vis else None, jornadas[-1][0] if jornadas else None, d_redesp] if x])
        sit_ag = "AGENDADO" if agendada else "SURPRESA"
        d_ult_ag = max([j[0] for j in jornadas if j[1] == "Cliente agendou coleta"], default=None)
        prazo_ok = (visitas[0][0] - despacho).days <= 7 if visitas else None
        ap_n = R.randrange(1, 900)
        compl = f"AP {ap_n}" + (f" BL {R.randrange(1, 9)}" if R.random() < 0.3 else "") if dom == "AP" else ("CS CASA" if dom == "CASA" else NULO)
        equip_iptv = 1 if R.random() < 0.15 else 0
        row = {h: NULO for h in HDR}
        row.update({
            "ORDEM DESCONEXÃO": oid, "DATA_DESCONEXAO": desc, "DATA_ENVIO_MOTOR": motor, "DATA_ENVIO": despacho,
            "DATA_COLETA": dcol or NULO, "DATA_DESPACHO": despacho, "DATA_DEVOLUCAO_CD": dcd or NULO,
            "ANOMES_DEVOLUCAO": dcd.strftime("%Y%m") if dcd else NULO, "ANOMES_COLETA": dcol.strftime("%Y%m") if dcol else NULO,
            "CLUSTER": c[0], "SITUACAO_CLIENTE": "INADIMPLENTE" if inad else "ADIMPLENTE", "ORIGEM_DESCONEXAO": "NEXT",
            "STATUS_RETENCAO": "RETIDO" if retido else "NÃO RETIDO",
            "DATA_RETENCAO_AGENDAMENTO": d_escolha or NULO,
            "TIPO_RETENCAO": ("RETIDO - LOJA" if coleta[2] == "LOJA" else "RETIDO - CORREIOS E LOJAS") if retido else "NI",
            "CANAL_RETENCAO": canal, "STATUS_COLETA": "COLETADO" if col else "NÃO COLETADO",
            "STATUS_VISITA": st_ult, "STATUS_ULTIMA_VISITA": st_ult,
            "PARCEIRO_INICIAL": p0[0], "PARCEIRO_FINAL": pf, "PARCEIRO_COLETA": coleta[1] if col else NULO,
            "RETIDO_CORREIOS_LOJA": coleta[2] if retido else NULO,
            "TIPO_MATERIAL": R.choices(["PREMIUM", "WIFI 6"], weights=[70, 30])[0],
            "STATUS_ATEMPORAL": "RETIDO" if retido else ("COLETADO" if col else "NÃO COLETADO"),
            "STATUS_COLETA_PADRAO": st_ult, "DT_ULT_OCORRENCIA": d_ult_oc, "SITUACAO_AGENDAMENTO": sit_ag,
            "STATUS_VISITA_PADRAO": st_ult, "DT_ULT_OCORRENCIA_VIS": ult_vis[0] if ult_vis else NULO,
            "COLETADO": "SIM" if col else "NÃO", "EMPRESA_AGENDADORA": "AURA" if d_ult_ag else "NI",
            "QTD_MATERIAL": 1 + equip_iptv, "TELEFONE_CELULAR": fone[2:10] + "XXX",
            "RUA": f"RUA FICTICIA {R.randrange(1, 999)}", "NUMERO": "XXXX", "COMPLEMENTO": compl, "BAIRRO": "BAIRRO FICTICIO",
            "BLOCO": f"BLOCO {R.randrange(1, 9)}" if dom == "AP" and R.random() < 0.4 else NULO,
            "CIDADE": c[3], "UF": c[1], "CEP": R.randrange(10000000, 99999999), "REGIONAL": c[2],
            "VISITADO": "SIM" if nvis else "NÃO", "DATA_VISITA": ult_vis[0] if ult_vis else NULO,
            "AGENDA_CUMPRIDA": ("SIM" if R.random() < 0.8 else "NÃO") if (agendada and nvis) else "NÃO",
            "DATA_ULT_DESP": d_redesp or despacho, "SITUACAO_AGENDAMENTO_ULT_DESP": sit_ag,
            "AGING_DESCONEXAO_ENVIO_MOTOR": 0, "AGING_ENVIO_MOTOR_DESPACHO": (despacho - motor).days,
            "AGING_DESCONEXAO_DESPACHO": (despacho - desc).days,
            "AGING_DESPACHO_COLETA": (dcol - despacho).days if col else NULO,
            "AGING_COLETA_DEVOLUCAO_CD": (dcd - dcol).days if dcd else NULO,
            "DETALHE_RETIDO": "NI", "QTDE_CONTATO_CLIENTE": contatos, "STATUS_ALOCACAO": "RETIDO" if retido else "ALOCADO",
            "STATUS_REALOCACAO": "REALOCADA" if pf != p0[0] else "NÃO REALOCADA", "TIPO_LOGIN": "Outros",
            "COBERTURA_PAP_DESPACHADO": NULO if prazo_ok is None else ("COM VISITA DENTRO DO PRAZO" if prazo_ok else "COM VISITA FORA DO PRAZO"),
            "QTDE_VISITA": "MAIS DE 5" if nvis > 5 else nvis, "QTDE_TOT_VISITA": nvis,
            "ORDEM_AGENDAVEL": "SIM" if fone_valido else "NÃO",
            "QTDE_WIFI6": 0, "QTDE_IPTV": equip_iptv, "QTDE_IPTV4": 0, "QTDE_HGU": 1, "QTDE_NI": 0, "QTDE_EQUIP": 1 + equip_iptv,
            "PRAZO_CUMPRIDO": "NÃO VISITADA" if prazo_ok is None else ("SIM" if prazo_ok else "NÃO"),
            "SLA_VISITA": "NÃO VISITADA" if prazo_ok is None else ("VISITA DENTRO DO PRAZO" if prazo_ok else "FORA DO PRAZO"),
            "SAFRA": "Safra", "PARCEIRO_ULT_AGENDAMENTO": pf if d_ult_ag else NULO, "DATA_ULT_AGENDAMENTO": d_ult_ag or NULO,
            "FLAG_AGENDADO_DEMANDA": "NÃO"})
        for k_, (d, p, st) in enumerate(visitas[:3]):
            row[f"DATA_VIS{k_+1}"], row[f"EMPRESA_VIS{k_+1}"], row[f"STATUS_COLETA_VIS{k_+1}"] = d, p[0], st
        if nvis > 3:
            row["DATA_VIS_M3"], row["EMPRESA_VIS_M3"], row["STATUS_COLETA_VIS_M3"] = visitas[-1][0], visitas[-1][1][0], visitas[-1][2]
        if nvis >= 1:
            row["AGING_DESPACHO_VIS1"] = (visitas[0][0] - despacho).days
            if col: row["AGING_DATA_VIS1_COLETA"] = (dcol - visitas[0][0]).days
        if nvis >= 2:
            row["AGING_VIS1_VIS2"] = (visitas[1][0] - visitas[0][0]).days; row["AGING_DESPACHO_VIS2"] = (visitas[1][0] - despacho).days
        if nvis >= 3:
            row["AGING_VIS2_VIS3"] = (visitas[2][0] - visitas[1][0]).days; row["AGING_DESPACHO_VIS3"] = (visitas[2][0] - despacho).days
        if nvis > 3:
            row["AGING_VIS3_ULT_VIS"] = (visitas[-1][0] - visitas[2][0]).days
        bi.append([row[h] for h in HDR])

        # ---------- a mesma ordem, como estaria em cada posicao anterior (cargas em sequencia) ----------
        # Nao consome o gerador aleatorio: a base do corte (--ref) sai identica com ou sem --posicoes.
        def dinamicos(P):
            vis = [v for v in visitas if v[0] <= P]
            jor = [j for j in jornadas if j[0] <= P]
            cl = coleta if (coleta and coleta[0] <= P) else None
            _, canal_p, ag_p, esc_p = [m for m in mud if m[0] <= P][-1]
            red = d_redesp if (d_redesp and d_redesp <= P) else None
            n, c_ = len(vis), cl is not None
            dc = cl[0] if c_ else None
            dd_ = dcd if (dcd and dcd <= P) else None
            ret = c_ and cl[2] in ("LOJA", "CORREIOS")
            uv = vis[-1] if vis else None
            su = uv[2] if uv else "NÃO VISITADO"
            pf_ = vis[-1][1][0] if vis else p0[0]
            sa = "AGENDADO" if ag_p else "SURPRESA"
            dua = max([j[0] for j in jor if j[1] == "Cliente agendou coleta"], default=None)
            pz = (vis[0][0] - despacho).days <= 7 if vis else None
            D = {
                "DATA_COLETA": dc or NULO, "DATA_DEVOLUCAO_CD": dd_ or NULO,
                "ANOMES_DEVOLUCAO": dd_.strftime("%Y%m") if dd_ else NULO, "ANOMES_COLETA": dc.strftime("%Y%m") if dc else NULO,
                "STATUS_RETENCAO": "RETIDO" if ret else "NÃO RETIDO", "DATA_RETENCAO_AGENDAMENTO": esc_p or NULO,
                "TIPO_RETENCAO": ("RETIDO - LOJA" if cl[2] == "LOJA" else "RETIDO - CORREIOS E LOJAS") if ret else "NI",
                "CANAL_RETENCAO": canal_p, "STATUS_COLETA": "COLETADO" if c_ else "NÃO COLETADO",
                "STATUS_VISITA": su, "STATUS_ULTIMA_VISITA": su, "PARCEIRO_FINAL": pf_, "PARCEIRO_COLETA": cl[1] if c_ else NULO,
                "RETIDO_CORREIOS_LOJA": cl[2] if ret else NULO, "STATUS_ATEMPORAL": "RETIDO" if ret else ("COLETADO" if c_ else "NÃO COLETADO"),
                "STATUS_COLETA_PADRAO": su,
                "DT_ULT_OCORRENCIA": max([x for x in [despacho, dc, uv[0] if uv else None, jor[-1][0] if jor else None, red] if x]),
                "SITUACAO_AGENDAMENTO": sa, "STATUS_VISITA_PADRAO": su, "DT_ULT_OCORRENCIA_VIS": uv[0] if uv else NULO,
                "COLETADO": "SIM" if c_ else "NÃO", "EMPRESA_AGENDADORA": "AURA" if dua else "NI",
                "VISITADO": "SIM" if n else "NÃO", "DATA_VISITA": uv[0] if uv else NULO,
                "AGENDA_CUMPRIDA": row["AGENDA_CUMPRIDA"] if (ag_p and n) else "NÃO",
                "DATA_ULT_DESP": red or despacho, "SITUACAO_AGENDAMENTO_ULT_DESP": sa,
                "AGING_DESPACHO_COLETA": (dc - despacho).days if c_ else NULO, "AGING_COLETA_DEVOLUCAO_CD": (dd_ - dc).days if dd_ else NULO,
                "QTDE_CONTATO_CLIENTE": len(jor), "STATUS_ALOCACAO": "RETIDO" if ret else "ALOCADO",
                "STATUS_REALOCACAO": "REALOCADA" if pf_ != p0[0] else "NÃO REALOCADA",
                "COBERTURA_PAP_DESPACHADO": NULO if pz is None else ("COM VISITA DENTRO DO PRAZO" if pz else "COM VISITA FORA DO PRAZO"),
                "QTDE_VISITA": "MAIS DE 5" if n > 5 else n, "QTDE_TOT_VISITA": n,
                "PRAZO_CUMPRIDO": "NÃO VISITADA" if pz is None else ("SIM" if pz else "NÃO"),
                "SLA_VISITA": "NÃO VISITADA" if pz is None else ("VISITA DENTRO DO PRAZO" if pz else "FORA DO PRAZO"),
                "PARCEIRO_ULT_AGENDAMENTO": pf_ if dua else NULO, "DATA_ULT_AGENDAMENTO": dua or NULO}
            for q in ("1", "2", "3", "_M3"):
                D[f"DATA_VIS{q}"] = D[f"EMPRESA_VIS{q}"] = D[f"STATUS_COLETA_VIS{q}"] = NULO
            for q in ("AGING_DESPACHO_VIS1", "AGING_DATA_VIS1_COLETA", "AGING_VIS1_VIS2", "AGING_DESPACHO_VIS2", "AGING_VIS2_VIS3",
                      "AGING_DESPACHO_VIS3", "AGING_VIS3_ULT_VIS"):
                D[q] = NULO
            for k_, (d, p, st) in enumerate(vis[:3]):
                D[f"DATA_VIS{k_+1}"], D[f"EMPRESA_VIS{k_+1}"], D[f"STATUS_COLETA_VIS{k_+1}"] = d, p[0], st
            if n > 3:
                D["DATA_VIS_M3"], D["EMPRESA_VIS_M3"], D["STATUS_COLETA_VIS_M3"] = vis[-1][0], vis[-1][1][0], vis[-1][2]
            if n >= 1:
                D["AGING_DESPACHO_VIS1"] = (vis[0][0] - despacho).days
                if c_: D["AGING_DATA_VIS1_COLETA"] = (dc - vis[0][0]).days
            if n >= 2:
                D["AGING_VIS1_VIS2"] = (vis[1][0] - vis[0][0]).days; D["AGING_DESPACHO_VIS2"] = (vis[1][0] - despacho).days
            if n >= 3:
                D["AGING_VIS2_VIS3"] = (vis[2][0] - vis[1][0]).days; D["AGING_DESPACHO_VIS3"] = (vis[2][0] - despacho).days
            if n > 3:
                D["AGING_VIS3_ULT_VIS"] = (vis[-1][0] - vis[2][0]).days
            return D
        if POS:
            chk = dinamicos(REF)                      # conferencia: no corte, o recalculo tem de dar a propria linha
            dif = [k_ for k_ in chk if str(chk[k_]) != str(row[k_])]
            assert not dif, (oid, dif)
            for P in POS:
                if desc <= P and despacho <= P:
                    rp = dict(row); rp.update(dinamicos(P))
                    bi_pos[P].append([rp[h] for h in HDR])

        # ---------- eventos (todas as ordens) ----------
        def tipo_ordem(d): return "BACKLOG" if (d.year, d.month) != (desc.year, desc.month) else "ENTRANTE"
        def add(d, macro, evento, status, origem="LogOrdens", js=NULO, tdesp=NULO, hora="17:15:22.000"):
            nonlocal eid
            eid += 1
            ev.append([eid, macro, tipo_ordem(d), oid, f"{d} 00:00:00", evento, status, "IOP", origem, d.strftime("%Y%m"),
                       f"{d} {hora}", f"{d} 00:00:00", js, tdesp, f"{d} 00:00:00", f"{d} 00:00:00"])
        def json_desp(p, ok=True):
            if not ok:
                return "{'results': 'ERR', 'error': 'Objeto ja existe', 'payload': None}"
            return ("{'results': 'OK', 'error': None, 'payload': {'pedido': {'itens': [{'produtos': [{'descricao': 'HGU', "
                    "'numeroDeSerie': '%012X', 'tipoProduto': 'HGU'}], 'frete': {'transportadora': {'id': '%d', 'nome': '%s', "
                    "'prazoDiasUteis': 7, 'motivoDevolucao': '%s'}}}], 'infosAdicionais': {'portabilidade': %s, "
                    "'segmentoCliente': '', 'adimplente': %s}}}}"
                    % (R.randrange(16**12), p[2], p[0], "Inadimplente" if inad else "Cancelamento",
                       "True" if R.random() < 0.25 else "False", "False" if inad else "True"))
        for (d, st, stc, emp, dsel) in jornadas:
            add(d, "AGENDAMENTO", "JORNADA AURA", "AGENDADO" if st == "Cliente agendou coleta" else
                ("NÃO AGENDADO - CONTATO NÃO RESPONSIVO" if st.startswith("Dados") else "UPLOAD NO AURA CONCLUÍDO"))
        if erro:
            add(d_erro, "Alocacao/Despacho", f"Despacho para {p0[2]} - {p0[0]}",
                "DESPACHO NAO PODE SER REALIZADO, ORDEM JA FOI DESPACHADA ANTERIORMENTE PARA O OPL", js=json_desp(p0, False),
                tdesp="Automático", hora="13:21:00.000")
            if d_redesp:
                add(d_redesp, "Alocacao/Despacho", f"Despacho para {p0[2]} - {p0[0]}", "DESPACHO ACEITO, AGUARDANDO PROGRAMACAO DE VISITA",
                    js=json_desp(p0), tdesp="Manual", hora="15:56:00.000")
        else:
            add(despacho, "Alocacao/Despacho", f"Despacho para {p0[2]} - {p0[0]}", "DESPACHO ACEITO, AGUARDANDO PROGRAMACAO DE VISITA",
                js=json_desp(p0), tdesp="Automático", hora="15:56:00.000")
        ant = p0
        for (d, p, st) in visitas:
            if p != ant:
                add(d - dt.timedelta(days=1), "Alocacao/Despacho", f"Despacho para {p[2]} - {p[0]}",
                    "DESPACHO ACEITO, AGUARDANDO PROGRAMACAO DE VISITA", js=json_desp(p), tdesp="Automático", hora="15:56:00.000")
                ant = p
            add(d, "Coleta", "Visita Realizada", st.lower(), origem="Toutbox", hora="14:18:56.000")

        # ---------- Aura (uma linha por disparo) ----------
        for (d, st, stc, emp, dsel) in jornadas:
            ops = [d + dt.timedelta(days=x) for x in (3, 4, 7, 8, 9, 10)]
            dias = ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"]
            aura.append([fone, fone if fone_valido else "", st, f"{d} 12:19:00", fone, stc, f"CLIENTE FICTICIO {i:05d}",
                         "RUA FICTICIA", R.randrange(1, 999), compl if compl != NULO else "N/A", "BAIRRO FICTICIO", c[3],
                         str(row["CEP"])[:7], c[1]] + [f"{o} 00:00:00" for o in ops] +
                        [emp, oid, "Não", f"{dias[dsel.weekday()]} {dsel.strftime('%d/%m/%Y')}" if dsel else "N/A"] + ["N/A"] * 8 +
                        ["Sim" if inad else "Nao", f"cliente.ficticio{i:05d}@exemplo.invalid" if tem_email else "", "N/A",
                         "CD Vivo", "AV FICTICIA", 2732, 0, "Maua", "SP", "09370-800", "",
                         "N/A", "N/A"])

        # ---------- Cerca eletronica (uma linha por visita) ----------
        for (d, p, st) in visitas:
            atip = p[0] == PARC_ATIPICO and c[0] == CLU_ATIPICO
            r = R.random()
            sem = r < (0.12 if atip else 0.04)
            fora = (not sem) and r < (0.40 if atip else 0.11)
            la_d, lo_d = c[5] + R.uniform(-0.08, 0.08), c[6] + R.uniform(-0.08, 0.08)
            dist = 0.0 if sem else (R.uniform(320, 2500) if fora else R.uniform(5, 290))
            la_o, lo_o = (0.0, 0.0) if sem else (la_d + dist / 111320.0, lo_d)
            oc = st   # o catalogo completo de ocorrencias da Toolbox esta pendente (pergunta T3)
            f = lambda v, n: f"{v:.{n}f}".replace(".", ",")
            proc = d + dt.timedelta(days=1)
            cerca.append([oid, oid, p[1], p[2], "Pedido Reversa", "", "", oc, d.strftime("%d/%m/%Y"),
                          f"{R.randrange(7, 19):02d}:{R.randrange(60):02d}:{R.randrange(60):02d}", f(la_o, 10), f(lo_o, 10),
                          f(la_d, 7), f(lo_d, 7), f(dist, 2), 300, "Sem coordenadas" if sem else ("Fora do raio" if fora else "Dentro do raio"),
                          "Não" if st == COLETOU else "Sim", "", proc.strftime("%d/%m/%Y"), "03:00:53"])

    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "base_ficticia")
    os.makedirs(pasta, exist_ok=True)
    for nome, hdr, linhas in (("base_por_ordem.csv", HDR, bi), ("eventos.csv", HDR_EV, ev), ("aura.csv", HDR_AURA, aura), ("cerca.csv", HDR_CERCA, cerca)):
        with open(os.path.join(pasta, nome), "w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(hdr)
            for r in linhas:
                assert len(r) == len(hdr), (nome, len(r), len(hdr))
                w.writerow(r)
        print(f"{nome}: {len(linhas)} linhas, {len(hdr)} colunas")

    # ---------- cargas em sequencia: a mesma base, como estaria em cada posicao ----------
    for P in POS:
        pp = os.path.join(pasta, "cargas", P.isoformat())
        os.makedirs(pp, exist_ok=True)
        iso = lambda s_: dt.date.fromisoformat(str(s_)[:10])
        br = lambda s_: dt.date(int(s_[6:10]), int(s_[3:5]), int(s_[0:2]))
        partes = (("base_por_ordem.csv", HDR, bi_pos[P]),
                  ("eventos.csv", HDR_EV, [r for r in ev if iso(r[4]) <= P]),
                  ("aura.csv", HDR_AURA, [r for r in aura if iso(r[3]) <= P]),
                  ("cerca.csv", HDR_CERCA, [r for r in cerca if br(r[8]) <= P]))
        for nome, hdr, linhas in partes:
            with open(os.path.join(pp, nome), "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh, delimiter=";")
                w.writerow(hdr)
                w.writerows(linhas)
        print(f"carga {P}: " + ", ".join(f"{n_} {len(l_)}" for n_, _, l_ in partes))


if __name__ == "__main__":
    main()
