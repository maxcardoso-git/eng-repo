"""API REST do motor (F4): ritos iniciados, pausados no portão e decididos por HTTP.

A API não tem regra própria: valida quem chama, registra o que foi feito e repassa à porta do rito
(`grafos.rito.PortaDoRito`). Quem decide continua sendo quem tem alçada (Art. 2); a API só anota
quem registrou.
"""
