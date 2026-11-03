# Dashboard Comercial Soma

Dashboard HTML com dados do Ploomes (negócios, propostas, empresas, motivos de perda, origens), atualizado automaticamente todo dia às **09h00 (Brasília)** por GitHub Actions.

## Como funciona
- `src/fetch_ploomes.py` busca os dados na API do Ploomes e gera `data.json`.
- `src/build.py` junta `template.html` + `data.json` + `brmap.json` (mapa) + `metas.json` + `logo.webp` em um único `index.html`.
- `.github/workflows/atualizar-dashboard.yml` roda às 12:00 UTC (09:00 BRT), sempre que o código em `main` muda, ou manualmente.
- O HTML gerado é gravado na branch **`dashboard`** (arquivo `index.html`). Se a variável `PUBLICAR_PAGES` for `true`, também é publicado no GitHub Pages.

## Configuração
1. **Secret obrigatório:** *Settings > Secrets and variables > Actions > Secrets* → `PLOOMES_USER_KEY` = User-Key da integração do Ploomes.
2. **GitHub Pages (opcional):** *Settings > Pages > Source: GitHub Actions* e criar a variável `PUBLICAR_PAGES` = `true` em *Settings > Secrets and variables > Actions > Variables*.
   Atenção: o site do Pages fica acessível a quem tiver o link (exceto em GitHub Enterprise com Pages privado), e o dashboard contém nomes de clientes e valores.
3. Rodar manualmente uma vez: *Actions > Atualizar dashboard comercial > Run workflow*.

## Metas
As metas do Ploomes estão zeradas, então o dashboard usa `src/metas.json`:
```json
{"2026-11": {"total": 500000, "401130218": 150000}}
```
Chave = mês; `total` = Soma inteira; demais chaves = Id da opção do campo "Empresa" do negócio:

| Id | Empresa |
|---|---|
| 401130223 | SOMA - SERVICOS OCUPACIONAIS E MEIO AMBI |
| 401130222 | CUIDAR CENTRO DE DIAGNOSTICO |
| 401130221 | SOMA SERVICOS DE SEGURANCA DO TRABALHO |
| 401130220 | SOMA-ENGENHARIA DE PROJETOS |
| 401130219 | SOMA TREINAMENTOS |
| 401130218 | SOMAR SOLUCOES |

Também é possível cadastrar na aba **Metas** do dashboard e usar "Exportar metas.json".

## Rodar localmente
```bash
PLOOMES_USER_KEY=... python3 src/fetch_ploomes.py src/data.json
python3 src/build.py index.html
```
