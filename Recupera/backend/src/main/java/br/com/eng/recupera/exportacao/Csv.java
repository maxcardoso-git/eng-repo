package br.com.eng.recupera.exportacao;

import java.util.List;
import java.util.Map;

/** CSV com ';' (Excel em portugues), UTF-8 com BOM, aspas quando preciso. */
public final class Csv {
    private Csv() {}

    public static String de(List<Map<String, Object>> linhas) {
        if (linhas.isEmpty()) return "﻿";
        var sb = new StringBuilder("﻿");
        var cols = linhas.get(0).keySet();
        sb.append(String.join(";", cols)).append('\n');
        for (var l : linhas) {
            boolean primeiro = true;
            for (String c : cols) {
                if (!primeiro) sb.append(';');
                primeiro = false;
                Object v = l.get(c);
                String s = v == null ? "" : v.toString();
                if (s.contains(";") || s.contains("\"") || s.contains("\n")) s = "\"" + s.replace("\"", "\"\"") + "\"";
                sb.append(s);
            }
            sb.append('\n');
        }
        return sb.toString();
    }
}
