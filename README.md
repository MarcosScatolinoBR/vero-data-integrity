# 🚀 Vero Data Integrity & Ingest Pipeline (v3.9.5)

Uma solução robusta, modular e orientada a objetos em Python para **Auditoria, Higienização e Data Quality** de bases de dados massivas. O sistema foi projetado especificamente para mitigar prejuízos financeiros em migrações de CRM, plataformas de E-commerce e pipelines de Marketing Digital, onde dados corrompidos geram falhas logísticas e desperdício de orçamento de anúncios.

## 💎 O Diferencial: Entrega em Duas Camadas
O Vero não entrega apenas dados limpos; ele entrega **inteligência de negócio** dividida estrategicamente para duas frentes da empresa:
1. **Relatório Técnico (Excel):** Um "Mapa de Erros GPS" com formatação condicional por cores para correção operacional rápida da equipe.
2. **Diagnóstico Executivo (PDF):** Um relatório de impacto financeiro e saúde da base estruturado para tomadores de decisão (Diretores e C-Levels).

## 🧠 Como a Engenharia Funciona nos Bastidores

* **IBGE Geographic Shield:** Sincronização automática em tempo real com a API pública do IBGE (base de 5.570 municípios do Brasil), blindada por fallback regional offline.
* **Algoritmo Fuzzy Matching:** Utilização de distância de Levenshtein (`thefuzz`) com corte de score calibrado em 85% para correção automática de erros severos de digitação e cognatos regionais (ex: `3 pontas` -> `Três Pontas`).
* **Filtro de Anomalias ASCII:** Expressões regulares (Regex) avançadas para identificar e isolar caracteres corrompidos (`&#@$*%`), formatos inválidos de telefones e erros estruturais em documentos (CPF/CNPJ).
* **Mecanismo Injetor de Caos (`VeroSynthesizer`):** Um ambiente completo de testes simulados que estressa o motor de higienização, garantindo a resiliência do pipeline.

## 📁 Estrutura do Projeto
```text
VeroProject/
├── core/
│   ├── validator.py     # Regras de validação (IBGE, Regex, Fuzzy)
│   └── reporter.py      # Motor de inteligência e geração de relatórios
├── analise/             # Pasta de entrada dos dados brutos/sujos
├── massa_dados/         # Output do sintetizador de testes (Injetor de Caos)
└── relatorios/          # Output final onde o PDF e o Excel são gerados
