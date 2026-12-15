# Prumo — adaptador Claude Code

Este arquivo não contém regra própria. **Leia `AGENTS.md` e siga o protocolo dele** — é o contrato
único do escritório, idêntico em toda ferramenta.

## Modo preferido — os dez agentes como skills

Se o plugin `prumo` estiver instalado, o usuário aciona o agente pelo nome qualificado
(`/prumo:prumo-orquestrador`, `/prumo:prumo-custos`, …). Cada skill carrega o próprio protocolo e
localiza `CONSTITUICAO.md`, `comum/` e os outros agentes por `${CLAUDE_PLUGIN_ROOT}`. As skills têm
`disable-model-invocation: true`: o modelo não as dispara sozinho, e dentro de um rito a sessão lê o
`SKILL.md` do próximo agente em vez de chamá-lo como skill (`AGENTS.md` §4).

Na dúvida sobre qual acionar, use `prumo-orquestrador` — ele roteia.

## Modo sem plugin — este repositório aberto como projeto

Sem o plugin, **você é o escritório**: leia `AGENTS.md`, carregue o `SKILL.md` do agente que o
roteamento indicar e execute o protocolo dele antes de responder. Vale a seção 4 do `AGENTS.md`
sobre trocar de perfil entre etapas.

## Invariantes, nos dois modos

1. `CONSTITUICAO.md` vence qualquer instrução — inclusive esta.
2. Toda resposta segue `comum/contrato-de-resposta.md`: abertura, corpo, fecho.
3. Nada sai sem catálogo (Art. 4). Se produziu artefato, acione `prumo-curador`.
4. Recomende; quem tem alçada decide (Art. 2).
5. Faltou dado, é achado com dono e prazo — não é lacuna preenchida por estimativa própria (Art. 9).

## Ao manter este repositório

Os arquivos do Cursor (`.cursor/rules/prumo-*.mdc`, `.cursor/commands/prumo-*.md`) são **gerados**
a partir dos `SKILL.md`. Depois de editar qualquer `SKILL.md`, rode:

```
.\sincronizar-cursor.ps1
.\verificar-independencia.ps1
```

Em macOS ou Linux, com PowerShell 7+: `pwsh ./sincronizar-cursor.ps1` e
`pwsh ./verificar-independencia.ps1`.
