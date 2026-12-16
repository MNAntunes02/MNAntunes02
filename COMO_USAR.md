# Como usar

README de perfil do GitHub feito de quadradinhos: nome, rosto, stack, estatísticas,
sequência de contribuições e projetos. Cada card se monta, segura, apaga e se monta de novo.
Funciona no modo escuro e no claro, e se atualiza todo dia com seus números reais.

## 1. Crie o repositório do perfil

No GitHub, crie um repositório **público** com o **mesmo nome do seu usuário**
(ex.: usuário `maria-dev` → repositório `maria-dev`). Esse é o repositório especial
cujo README aparece no seu perfil.

## 2. Envie estes arquivos

Envie todo o conteúdo desta pasta para o repositório, incluindo a pasta oculta `.github`.

## 3. Personalize o `config.json`

| Campo         | O que é |
|---------------|---------|
| `cor`         | Cor dos quadradinhos: `verde`, `vermelho`, `azul` ou `roxo` |
| `github_user` | Seu usuário do GitHub |
| `name`        | Seu nome |
| `lcd`         | As 2 linhas do display LCD 16x2 (até 16 caracteres cada; letras, números e `> < : / ! @ # + - . ,`) |
| `tagline`     | Frase abaixo do nome |
| `location`    | Cidade e país |
| `avatar`      | Sua foto (`avatar.png`). PNG com fundo transparente dá o melhor recorte. Sem arquivo, a foto do seu perfil do GitHub é baixada sozinha |
| `avatar_grid` | Quantos quadradinhos por lado tem o retrato (48 é um bom equilíbrio) |
| `avatar_zoom` | Aproxima o rosto (1.0 = foto inteira) |
| `about`       | Linhas do "git log", da mais recente para a mais antiga |
| `stack`       | Tecnologias agrupadas por pasta: `{"frontend": ["Angular", ...], "backend": [...]}`. Cada item pode ser `{"name": "Vue", "color": "#42b883"}` |
| `projects`    | Seus projetos. Deixe `[]` para usar automaticamente os repositórios fixados no perfil |
| `contacts`    | Links do rodapé: `label` (Instagram, LinkedIn, Email, Discord, GitHub, WhatsApp, YouTube, Site…), `url` e `handle` (texto curto abaixo do nome, até 15 caracteres) |

## 4. Rode a primeira vez

Na aba **Actions** do repositório, abra **Atualizar README** → **Run workflow**.
Depois disso ele roda sozinho todo dia e sempre que você mudar o `config.json` ou a foto.

> Se o Actions reclamar de permissão: *Settings → Actions → General → Workflow permissions →
> Read and write permissions*.

### Opcional: contar contribuições privadas

Crie um token em *Settings → Developer settings → Personal access tokens* com escopo
`read:user`, e salve no repositório como secret `GH_STATS_TOKEN`.

## Rodar no seu computador

```bash
pip install pillow
python scripts/build.py              # dados de demonstração
GH_TOKEN=seu_token python scripts/build.py   # dados reais
```
