# Dashboard Comercial Soma

Dashboard HTML com dados do Ploomes (negócios, propostas, empresas, motivos de perda, origens), atualizado automaticamente todo dia às **09h00 (Brasília)** por GitHub Actions.

## Como funciona
- `src/fetch_ploomes.py` busca os dados na API do Ploomes e gera `data.json`.
- `src/build.py` junta `template.html` + `data.json` + `brmap.json` (mapa) + `metas.json` + `logo.webp` em um único `index.html`.
- `.github/workflows/atualizar-dashboard.yml` tem tentativas agendadas às 05:07, 06:37, 07:23, 08:13 e 08:41 (Brasília). O agendamento do GitHub atrasa ou descarta disparos, então a primeira que rodar atualiza o dashboard e as demais do dia se encerram sozinhas; também roda quando o código em `main` muda, ou manualmente.
- O HTML gerado é publicado no GitHub Pages (o endereço aparece em Settings > Pages, visível só para administradores).

## Configuração
1. **Secret obrigatório:** *Settings > Secrets and variables > Actions > Secrets* → `PLOOMES_USER_KEY` = User-Key da integração do Ploomes.
2. **Secret obrigatório (login):** `DASHBOARD_USUARIOS` com uma linha `usuario:senha` por pessoa, por exemplo:
   ```
   ricardo.ti:SenhaForteAqui
   maria.vendas:OutraSenhaForte
   ```
   Os dados são comprimidos e criptografados (AES-256-GCM; senha derivada com PBKDF2-SHA256, 310 mil iterações). Sem usuário e senha válidos a página não mostra nenhum número. Para incluir, remover ou trocar senhas, edite o secret e rode o workflow. A sessão fica aberta até fechar a aba ou clicar em "Sair".
3. **GitHub Pages:** *Settings > Pages > Build and deployment > Source: GitHub Actions*.
   Atenção: o repositório é público e o site do Pages fica acessível a quem tiver o link. O código não contém dados nem a chave do Ploomes (ela fica só no secret), mas os dados do dashboard publicado só abrem com usuário e senha.
4. Rodar manualmente uma vez: *Actions > Atualizar dashboard comercial > Run workflow*.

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

Também é possível cadastrar na aba **Metas** do dashboard e usar "Exportar metas.json". O que é digitado na aba fica só no navegador de quem digitou; para valer para todos, exporte e grave o conteúdo em `src/metas.json`.

Na aba **Metas** o dashboard mostra meta x realizado no total, por empresa (tabela) e por empresa e mês (matriz), respeitando os filtros de período e empresa. O realizado é o valor vendido pela data de fechamento, e o % compara só os meses que têm meta cadastrada.

## Rodar localmente
```bash
PLOOMES_USER_KEY=... python3 src/fetch_ploomes.py src/data.json
python3 src/build.py index.html
```
