# AuroraPet — Ecossistema de Resgate Cidadão, Gestão de ONGs e Adoção Afetiva

Plataforma social full-stack e projeto de engenharia de banco de dados voltado à **proteção animal, transparência no 3º setor e impacto humano**, unindo:
1. **Fundação Relacional & Governança de Dados (MySQL 8.0 + SQLite):** modelagem completa com integridade referencial, índices de performance, trigger financeira automatizada, views de prestação de contas e **17 consultas analíticas de impacto social e territorial**.
2. **Aplicação Web Mobile-First (Python / Flask + Leaflet Maps):** sistema interativo conectando **registro fotográfico de animais na rua**, **cálculo geoespacial da ONG mais próxima com vaga**, **vitrine de adoção estilo Tinder com visita presencial**, **acompanhamento de saúde emocional com responsabilidade médica**, **carteira digital de vacinação** e **mural comunitário de fotos e comentários**.

---

## Diferencial Social & Humano: Adoção e Saúde Emocional

O **AuroraPet** incentiva a adoção responsável destacando o papel do vínculo humano-animal como aliado na construção de rotina, estímulo a caminhadas e acolhimento afetivo para pessoas que enfrentam **ansiedade, depressão, luto (perda de parentes) e solidão**.

> **Compromisso Ético e Clínico:** toda a plataforma exibe orientação explícita de que o convívio com um pet é um **suporte afetivo complementar de bem-estar** e **nunca substitui avaliação, psicoterapia ou tratamento médico**, recomendando sempre o acompanhamento com profissional de saúde. O sistema conta também com um módulo dedicado para publicação de **Pareceres e Indicações Médicas (`CRM/CRP`)**.

---

## Principais Funcionalidades

### 1. Resgate Cidadão & Mapeamento de Animais na Rua
- **Fotografia na Rua + Perfil Automático:** qualquer pessoa pode fotografar um animal avistado (câmera do celular ou upload), gerando imediatamente o perfil rastreável do pet (`RUA-2026-XXXX`).
- **ONG Mais Próxima com Vaga Disponível:** cálculo geoespacial (fórmula de Haversine) cruzado com a **lotação em tempo real** das ONGs para recomendar o abrigo mais próximo apto a receber o animal ou traçar a rota no mapa.
- **Mapa Comunitário & Relatório Territorial:** mapa interativo (Leaflet + OpenStreetMap) com todos os pontos sinalizados, tabela consolidada de incidência por bairro (`vw_mapa_pontos_rua_por_bairro`) e exportação direta em **CSV** (`/relatorio/mapeamento-rua.csv`).

### 2. Match de Adoção "Estilo Tinder" com Visita Presencial
- **Cards Deslizáveis (*Swipe*):** apresentação visual dos animais disponíveis com filtros por espécie e **afinidade emocional** (*Companhia Calma — Ansiedade & Rotina*, *Acolhimento Afetivo — Solidão & Luto*, *Energia & Caminhadas*).
- **Adoção Responsável Presencial na ONG:** ao escolher um pet, o usuário agenda a **visita presencial na ONG acolhedora** (visualizando endereço, rota no Google Maps, telefone e horário de recepção) para entrevista e assinatura do Termo de Responsabilidade.

### 3. Diretório Público & Painel Operacional para ONGs
- **Transparência e Acesso:** consulta pública de capacidade/lotação (`vagas_ocupadas / capacidade_maxima`), telefone/WhatsApp, rota no mapa, chave PIX copiável, insumos prioritários (ração/medicamentos) e campanhas financeiras ativas.
- **Modo Perfil ONG:** alternador rápido no topo da interface para gerenciar recepção e capacidade, **acolher animais da fila de rua** (atualizando vagas automaticamente) e **confirmar adoções presenciais** (registrando o `Adotante` com termo assinado e liberando vaga no abrigo).

### 4. Perfil Completo do Pet & Carteira Digital de Vacinação
- Criação de perfil tanto para animais acolhidos por ONGs quanto para pets de tutores/adotantes.
- Registro de código/microchip (`AUR-2026-XXXX`), castração, histórico de cuidados voluntários (`Cuidado_Pet`) e **Carteira Digital de Vacinas, Vermífugos e Consultas** com controle de data da próxima dose.

### 5. Mural Comunitário & Governança SQL ao Vivo
- **Feed Social:** publicação de fotos e atualizações pelas ONGs, voluntários e adotantes, com curtidas de apoio e comentários abertos.
- **Prestação de Contas & Explorador SQL:** acompanhamento em tempo real das campanhas (`vw_dashboard_campanhas`), doações com atualização via trigger (`trg_atualiza_historico_doador`) e execução ao vivo das **15 consultas analíticas da Parte 3 + 2 views territoriais/operacionais da v2**.

---

## Arquitetura Relacional

```mermaid
erDiagram
    ONG ||--o{ PET : "acolhe"
    ONG ||--o{ SINALIZACAO_RUA : "recebe_chamado"
    ONG ||--o{ INTERESSE_ADOCAO : "agenda_visita"
    ADOTANTE ||--o{ PET : "adota_com_termo"
    PET ||--o{ CUIDADO_PET : "recebe_atendimento"
    VOLUNTARIO ||--o{ CUIDADO_PET : "realiza"
    PET ||--o{ VACINA_REGISTRO_PET : "carteira_digital"
    PET ||--o| SINALIZACAO_RUA : "origem_rua"
    PET ||--o{ INTERESSE_ADOCAO : "match_card"
    PET ||--o{ MURAL_POSTAGEM : "evolucao"
    MURAL_POSTAGEM ||--o{ MURAL_COMENTARIO : "interacoes"
    DOADOR ||--o{ DOACAO : "contribui"
    CAMPANHA ||--o{ DOACAO : "arrecada"
```

---

## Estrutura do Repositório

```text
aurora/
├── app.py                              # Aplicação Flask, API REST, SVG dinâmico e exportação CSV
├── db_engine.py                        # Motor SQLite local (DDL, Trigger, Views e Seeds Recife/RMR)
├── start_server.py                     # Servidor Waitress pronto para uso local (porta 5080)
├── seed_demo.py                        # Utilitário CLI para popular/resetar banco de demonstração
├── INICIAR_AURORA.bat                  # Atalho de execução rápida no Windows
├── templates/
│   └── index.html                      # Interface web mobile-first (5 módulos integrados)
├── static/
│   ├── css/style.css                   # Design responsivo AuroraPet
│   └── js/app.js                       # Gestos swipe Tinder, Mapa Leaflet e integração REST
├── sql/                                # Pacote Oficial MySQL 8.0 (Engenharia de Banco de Dados)
│   ├── 01_schema.sql                   # DDL original coerente com o DER (7 entidades + índices)
│   ├── 02_views_triggers.sql           # Trigger trg_atualiza_historico_doador + Views Parte 3
│   ├── 03_seeds.sql                    # Massa operacional base (57 registros contextualizados)
│   ├── 04_consultas_impacto.sql        # As 15 consultas analíticas oficiais de impacto social
│   └── 05_evolucao_ecossistema_v2.sql  # Expansão relacional v2 (ONGs, Rua, Vacinas, Matches, Mural)
├── docs/                               # Documentação Acadêmica & Modelagem Conceitual/Lógica/Física
│   ├── Projeto-AuroraPet-conforme-modelo.pdf
│   ├── Projeto-AuroraPet-Modelagem-de-Banco-de-Dados.pdf
│   ├── aurora-parte2-DER.pdf
│   ├── Aurora-dicionario.pdf
│   └── parte-3-banco-final.pdf
├── tests/
│   └── test_app.py                     # Suíte de testes automatizados de ponta a ponta
├── Dockerfile
├── docker-compose.yml                  # Subida opcional MySQL 8.4 + Aplicação Web
└── requirements.txt
```

---

## Como Executar Localmente na Sua Máquina

### Opção 1 — Execução Direta em Python (Recomendada — Zero configuração externa)

```powershell
# 1. Entre na pasta do projeto
cd aurora

# 2. Crie e use o ambiente virtual (caso ainda não exista)
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 3. Inicie o servidor (cria e popula o banco local automaticamente)
.\.venv\Scripts\python.exe start_server.py
```
*(No Windows, você também pode clicar duas vezes em `INICIAR_AURORA.bat`).*

Abra no navegador: **`http://127.0.0.1:5080`**

Para recriar os dados de demonstração do zero a qualquer momento:
```powershell
.\.venv\Scripts\python.exe seed_demo.py --reset
```

### Rodando os Testes Automatizados

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Opção 2 — Banco MySQL 8.4 + Web via Docker Compose

```powershell
docker compose up -d --build
```

---

## Roadmap Próxima Versão (v2.1)

- **Autenticação e Controle de Acesso (RBAC):** login dedicado diferenciando contas de **Cidadão/Adotante**, **Perfil Institucional ONG** e **Profissional de Saúde Parceiro (CRM/CRP)**.
- **Notificações Automáticas:** lembretes de reforço vacinal e alertas em tempo real para ONGs próximas quando um resgate urgente for sinalizado.

---

## Créditos Acadêmicos (Fundação de Banco de Dados — UNIVERSO Recife)

A base conceitual, lógica e física de Banco de Dados (Partes 1, 2 e 3 — Curso Superior de Tecnologia em Análise e Desenvolvimento de Sistemas, **UNIVERSO Recife**, 2026) foi desenvolvida pela equipe:
- **João Victor Viana Oliveira Silva**
- Aughusto José Brito da Silva
- Brener Santana Magalhães
- João Kleber Queiroz da Silva
- Leonardo Coelho Nunes
- Pedro Henrique Reis Alcantara da Silva
