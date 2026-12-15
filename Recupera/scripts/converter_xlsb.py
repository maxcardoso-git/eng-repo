#!/usr/bin/env python3
"""Converte as planilhas da Vivo (.xlsb e .xlsx) em CSV UTF-8 com ';', uma aba por arquivo, datas em ISO.
Uso: python scripts/converter_xlsb.py entrada.xlsb [saida_dir]
Requer: pip install pyxlsb openpyxl
O backend nao le .xlsb (Apache POI nao cobre o formato binario); este script e o caminho oficial."""
import csv, datetime, os, re, sys


def serial(v):
    if isinstance(v, float) and 40000 < v < 60000 and v == int(v):
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(v))).isoformat()
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.isoformat(sep=" ") if isinstance(v, datetime.datetime) else v.isoformat()
    return "" if v is None else str(v)


def nome_aba(s):
    return re.sub(r"[^A-Za-z0-9_]+", "_", s.strip().strip('"')).strip("_")


def gravar(caminho, linhas):
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        for r in linhas:
            w.writerow([serial(c) for c in r])
    print(caminho, len(linhas) - 1, "linhas")


def main():
    entrada = sys.argv[1]
    saida = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(entrada))
    base = os.path.splitext(os.path.basename(entrada))[0]
    if entrada.lower().endswith(".xlsb"):
        from pyxlsb import open_workbook
        with open_workbook(entrada) as wb:
            for aba in wb.sheets:
                with wb.get_sheet(aba) as sh:
                    linhas = [[c.v for c in r] for r in sh.rows()]
                gravar(os.path.join(saida, f"{base}__{nome_aba(aba)}.csv"), linhas)
    else:
        import openpyxl
        wb = openpyxl.load_workbook(entrada, data_only=True, read_only=True)
        for ws in wb.worksheets:
            linhas = [list(r) for r in ws.iter_rows(values_only=True)]
            gravar(os.path.join(saida, f"{base}__{nome_aba(ws.title)}.csv"), linhas)


if __name__ == "__main__":
    main()
