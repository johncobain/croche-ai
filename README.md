# Crochê AI — Oficina Local de Engenharia Reversa e Auditoria de Receitas

Sistema local para projetar, modelar, auditar matematicamente e documentar receitas de crochê em português brasileiro, utilizando **Padrão US (CYC)** para a notação dos pontos (com ressalva para preservar o **Padrão Brasileiro** quando a receita de referência já vier em PT-BR).

O projeto combina uma **base técnica estruturada** (catálogo de fios brasileiros, regras matemáticas de modelagem, glossário oficial e tabelas de medidas), um **agente especialista** configurado em [`GEMINI.md`](GEMINI.md) e um **auditor determinístico em Python** ([`scripts/auditor_receita_croche.py`](scripts/auditor_receita_croche.py)) que verifica carreira por carreira antes que a receita seja entregue.

---

## Princípios do Projeto

- **Notação US (CYC) como padrão principal:** utiliza siglas US (`sc`, `hdc`, `dc`, `tr`, `dtr`, `sl st`, `ch`, `inc`, `dec`, `sk`, `MR`, `Row`/`Rnd`) com documentação em português brasileiro. Caso a receita de referência já esteja em **PT-BR** (`pb`, `mpa`, `pa`, `aum`, `dim`, `corr`, `AM`, `Carr.`), o padrão PT-BR é preservado integralmente. Nunca mistura padrões na mesma receita.
- **Zero Invenção:** detalhes que não são visíveis na referência são declarados como `[Não identificável]` junto com a solução técnica mais viável.
- **Auditoria Matemática Obrigatória:** toda receita gerada passa pelo script auditor para confirmar pontos consumidos, pontos produzidos e compatibilidade entre carreiras consecutivas.
- **Transparência de Validação:** receitas geradas por IA nunca são marcadas como testadas fisicamente sem retorno real do artesão.

---

## Estrutura do Repositório

```text
croche-ai/
├── GEMINI.md                          # Instruções do agente (Projetista Técnico de Crochê)
├── README.md                          # Documentação do projeto e fluxos de uso
├── base/
│   ├── catalogo_fios_br.json          # Catálogo de fios BR (Tex, CYC, peso, metragem, agulha, equivalentes)
│   ├── glossario_oficial.md           # Siglas BR, equivalências US/UK, anatomia do ponto e pontos especiais
│   ├── regras_modelagem.md            # Fórmulas de amostra (gauge), círculo plano, volumes 3D e vestuário
│   └── padroes_medidas.md             # Tabelas de medidas padrão (vestuário, acessórios, decoração, amigurumi)
├── scripts/
│   ├── auditor_receita_croche.py      # CLI de auditoria matemática (Nível 1) e consulta ao catálogo de fios
│   └── gerador_grafico_croche.py      # Gerador de gráficos vetoriais (SVG/PNG) com símbolos internacionais CYC
├── referencias/                       # Imagens, fotos e prints de referência salvos pelo usuário
└── receitas/                          # Acervo local organizado em uma pasta por receita
    └── granny_heart/                  # Exemplo de pasta de receita completa
        ├── granny_heart.md            # Receita técnica auditada (11 seções)
        ├── granny_heart.svg           # Gráfico vetorial CYC com legenda
        └── granny_heart.png           # Imagem em alta resolução (2×) do gráfico
```

---

## Sistema de 3 Níveis de Validação

Toda receita do acervo recebe obrigatoriamente um selo de validação:

| Nível | Status | Critério |
| :--- | :--- | :--- |
| **Nível 1** | `MATEMATICAMENTE CONFERIDA` | Contagens de pontos, aumentos, diminuições e transições entre carreiras auditadas sem inconsistências pelo script. |
| **Nível 2** | `TECNICAMENTE FUNDAMENTADA / NÃO TESTADA` | Passou no Nível 1 e possui fio, Tex, agulha, modelagem e medidas coerentes com a base técnica. **Teto máximo para receitas recém-geradas pela IA.** |
| **Nível 3** | `PROTOTIPADA E VALIDADA` | Peça executada fisicamente pelo usuário, com medidas finais, consumo real de fio e eventuais ajustes registrados na receita. |

---

## Funcionalidades

### 1. Geração Técnica de Receitas (Agente + Base de Conhecimento)
Ao acionar o agente local (ex.: via **Antigravity CLI**), ele consulta automaticamente os arquivos em `base/`, cria uma pasta dedicada em `receitas/<nome>/`, salva a receita em `receitas/<nome>/<nome>.md` (seguindo 11 seções padronizadas), audita a matemática e gera automaticamente o gráfico técnico (`<nome>.svg` e `<nome>.png`):

0. **Cabeçalho de Controle** (nome, categoria, nível de validação, notação US ou PT-BR e dificuldade)
1. **Análise da Referência** (classificação explícita em `[Confirmado visualmente]`, `[Tecnicamente provável]`, `[Estimado]` e `[Não identificável]`)
2. **Sugestão de Fio e Materiais** (Tex, CYC, marcas brasileiras, agulha em mm e aviamentos)
3. **Quantidade Estimada de Material** (novelos, gramas e metros por cor já com 15%–20% de margem de segurança)
4. **Medidas da Peça** (medidas do usuário ou Medidas Padrão de Referência com tolerância em cm)
5. **Técnicas e Abreviações** (tabela de siglas e explicação passo a passo de pontos especiais)
6. **Amostra (Gauge) e Cálculos Base** (pontos × carreiras em 10 × 10 cm e lógica de aumentos/diminuições)
7. **Receita Completa** (carreiras numeradas, sentido de trabalho, alças e contagem final obrigatória)
8. **Montagem e Acabamento** (costura, enchimento, bordados, arremates e bloqueio conforme a fibra)
9. **Conferência Final (Checklist de Auditoria)**
10. **Observações e Pontos de Atenção** (riscos, adaptações de tamanho e guia para promover ao Nível 3)

### 2. Base de Conhecimento Técnica (`base/`)
- **[`catalogo_fios_br.json`](base/catalogo_fios_br.json):** 15 fios comerciais no Brasil (Círculo, Pingouin, Cisne, EuroRoma e Fio de Malha Premium), do `Tex 151` (CYC 0 — Cléa 1000) ao `Tex 2500` (CYC 6 — Fio de Malha Premium), com composição, peso, metragem, faixa de agulha e equivalentes.
- **[`glossario_oficial.md`](base/glossario_oficial.md):** dicionário técnico BR/US/UK para engenharia reversa sem falsos cognatos (ex.: `dc` US ≠ `dc` UK), anatomia do ponto (`AT`/`BLO`, `AF`/`FLO`, 3ª alça, relevo) e pontos especiais (pipoca, puff, bolha, picô, caranguejo, `pbc`, `pb (X)`).
- **[`regras_modelagem.md`](base/regras_modelagem.md):** conversão de amostra ($P_{cm}$, $C_{cm}$), regra do $\pi$ para círculos planos ($\Delta P$ por tipo de ponto), aumentos desencontrados, diagnóstico de embabadamento/encanoamento, esferas/cilindros/cones/ovais 3D e modelagem de vestuário (cavas 3-2-1, decote redondo e raglan top-down).
- **[`padroes_medidas.md`](base/padroes_medidas.md):** medidas padrão de referência para vestuário adulto feminino (PP–XG + folga de vestibilidade), infantil/bebê (RN–8 anos), gorros, cachecóis, golas, bolsas, mesa posta, tapetes, mantas, almofadas e categorias de amigurumi.

### 3. Auditor Matemático e Consultor de Fios (`scripts/auditor_receita_croche.py`)
Script Python 3 puro (**sem dependências externas**) com 5 subcomandos:

| Subcomando | Função |
| :--- | :--- |
| `auditar <arquivo>` | Lê uma receita `.md`/`.txt`, calcula pontos consumidos e produzidos por carreira, valida compatibilidade entre carreiras e checa o total declarado. Suporta `--json`. Retorna `exit code 0` (aprovada) ou `1` (reprovada). |
| `novelos --fio <fio> --metros <m>` | Calcula novelos, peso total (g) e metragem total (m) já incluindo margem de segurança (`--margem`, padrão `0.20`). |
| `agulha --fio <fio> --mm <num>` | Valida se a agulha está dentro da faixa técnica do fio (com flag `--amigurumi` para tensão fechada). |
| `equivalentes --fio <fio>` | Lista equivalentes diretos do catálogo e sugestões adicionais por proximidade de Tex (`--tolerancia`, padrão `0.15` = ±15%). |
| `testar` | Executa a bateria de autotestes (auditoria de receita, novelos, agulha e equivalentes). |

### 4. Gerador de Gráficos Vetoriais CYC (`scripts/gerador_grafico_croche.py`)
Gera automaticamente diagramas vetoriais **SVG** (e opcionalmente **PNG** em alta resolução via `rsvg-convert` ou `inkscape`) diretamente a partir de qualquer receita `.md`/`.txt` auditada — tanto em **Padrão US** quanto em **PT-BR**. Desenha os símbolos internacionais CYC (`MR`, `ch`, `sl st`, `sc`, `hdc`, `dc`, `tr`, `dtr`, aumentos/leques convergentes na base e diminuições convergentes no topo), legenda automática US + PT-BR, numeração de voltas e paleta colorida por parte.

| Opção CLI | Descrição |
| :--- | :--- |
| `<receita>` | Caminho do arquivo `.md`/`.txt` com as voltas/carreiras. |
| `-o, --saida <arq.svg>` | Caminho do SVG de saída (padrão: mesmo nome da receita com extensão `.svg` na mesma pasta). |
| `--layout <modo>` | `auto` (padrão — detecta automaticamente), `circular` (sousplats/círculos), `quadrado` (granny squares/motivos com 4 cantos) ou `linear` (carreiras `Row` em ida e volta). |
| `--cores "<hex1,hex2,...>"` | Paleta hexadecimal personalizada aplicada a cada troca de cor/parte (`Cor A`, `Cor B`, `Cor C`...). |
| `--titulo "<texto>"` | Sobrescreve o título extraído do cabeçalho `#` da receita. |
| `--png` | Exporta também a versão `.png` em alta resolução (2×) ao lado do `.svg`. |

```bash
# Layout automático + exportação PNG na mesma pasta da receita
python3 scripts/gerador_grafico_croche.py receitas/granny_heart/granny_heart.md --png

# Forçar layout específico e personalizar cores e título
python3 scripts/gerador_grafico_croche.py receitas/sousplat/sousplat.md \
  --layout circular \
  --cores "#C25E60,#A8844A,#4B7B65" \
  --titulo "Sousplat Clássico" \
  --png
```

---

## Pré-requisitos e Validação do Ambiente

- **Python 3.9+** (apenas biblioteca padrão — não requer `pip install`)
- **Antigravity CLI** (para execução local do fluxo completo com leitura de imagens, base, auditoria e geração de gráficos)
- **Opcional para exportação `--png`:** `rsvg-convert` (pacote `librsvg2-bin`) ou `inkscape` (o `.svg` funciona sem nenhum programa extra)

### Teste inicial do ambiente

```bash
cd croche-ai
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json testar
```

Se todos os 4 testes passarem e o comando retornar `exit code 0`, o auditor e o catálogo estão integrados corretamente.

---

## Exemplos de Comandos do Auditor (CLI)

```bash
# 1. Auditar uma receita salva em Markdown (saída legível ou JSON)
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json auditar receitas/granny_heart/granny_heart.md
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json auditar receitas/granny_heart/granny_heart.md --json

# 2. Calcular novelos com 20% de margem de segurança (aceita ID ou nome parcial)
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json novelos --fio "Barroco 6" --metros 400 --margem 0.20

# 3. Validar compatibilidade entre fio e agulha (normal ou modo amigurumi)
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json agulha --fio "circulo_amigurumi" --mm 2.5 --amigurumi
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json agulha --fio "Anne" --mm 2.0

# 4. Consultar equivalentes diretos e similares por Tex (±15%)
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json equivalentes --fio "Anne"
```

---

## Fluxos de Casos de Uso

### Visão Geral do Ciclo de Vida de uma Receita

```mermaid
flowchart LR
    A["Referência (Foto / Texto)"] --> B["Agente analisa + consulta base/"]
    B --> C["Gera receitas/peca/peca.md"]
    C --> D["Auditor Python (Nível 1)"]
    D -- "Erro de contagem" --> B
    D -- "Aprovada" --> G1["Gerador de Gráfico (SVG + PNG)"]
    G1 --> E["Receita Nível 2"]
    E --> F["Amostra 15x15 cm"]
    F -- "Amostra divergiu" --> G["Recálculo por Gauge"]
    G --> D
    F -- "Amostra bateu" --> H["Prototipagem Física"]
    H --> I["Registro de dados reais -> Nível 3"]
```

---

### Caso de Uso 1: Da Foto de Referência até a Receita Auditada + Gráfico (Nível 1 → Nível 2)
**Quando usar:** você encontrou uma foto ou print de uma peça e quer gerar a receita técnica completa com gráfico vetorial e imagem PNG.

1. Salve a(s) imagem(ns) na pasta `referencias/` (ex.: `referencias/granny_heart.png`).
2. Acione o agente no diretório `croche-ai/` informando medidas e preferência de fio:
   > *"Analise `referencias/granny_heart.png`. Quero fazer com 10 cm de largura usando fio Cléa (pode sugerir do catálogo). Gere a receita completa, audite com o script e gere o gráfico."*
3. O agente lê `base/`, consulta `novelos`/`agulha`/`equivalentes`, cria a pasta `receitas/granny_heart/`, salva `granny_heart.md`, executa `auditar --json`, gera `granny_heart.svg` e `granny_heart.png` e entrega a receita classificada como **Nível 2**.

---

### Caso de Uso 2: Criação a Partir de Descrição Textual (Sem Imagem)
**Quando usar:** você quer projetar uma peça sob medida (ou usando medidas padrão) apenas descrevendo o modelo.

1. Solicite ao agente:
   > *"Projete um sousplat redondo de 38 cm de diâmetro em ponto alto com acabamento em ponto picô, usando Barroco Maxcolor 4/6. Salve em `receitas/sousplat_classico/`, audite e gere o gráfico."*
2. O agente aplica a regra do $\pi$ (`regras_modelagem.md`), valida o diâmetro padrão (`padroes_medidas.md`), calcula novelos e agulha via script, audita cada carreira até aprovar no Nível 1/2 e gera o gráfico circular em SVG/PNG.

---

### Caso de Uso 3: Recálculo por Amostra (Gauge)
**Quando usar:** você teceu a amostra recomendada (`15 × 15 cm`, medindo os `10 × 10 cm` centrais) e a sua tensão deu diferente da prevista na receita.

1. Informe os valores reais da sua amostra ao agente:
   > *"Na minha amostra para `receitas/granny_heart/granny_heart.md`, consegui 20 sc e 24 carreiras em 10 × 10 cm com agulha 1,75 mm. Recalcule a receita para manter os 10 cm de largura, atualize a quantidade de fio, reaudite e regere o gráfico."*
2. O agente recalcula $P_{cm}$ e $C_{cm}$, ajusta múltiplos/progressões, reexecuta o auditor e atualiza o `.md`, `.svg` e `.png`.

---

### Caso de Uso 4: Substituição de Fio (Aproveitamento de Estoque)
**Quando usar:** você já tem um fio em casa e quer adaptar uma receita existente ou verificar equivalência técnica.

1. Consulte equivalentes diretamente no terminal ou peça ao agente:
   > *"Quero adaptar `receitas/sousplat_classico/sousplat_classico.md` para usar EuroRoma Barbante nº 6 que já tenho em casa. Verifique equivalência de Tex, ajuste agulha e novelos com o script e atualize a receita."*
2. O script valida a diferença de Tex, faixa de agulha e novo cálculo de novelos (com margem de segurança), mantendo a receita matematicamente auditada.

---

### Caso de Uso 5: Adaptação de Receita Internacional (UK → US ou Fios BR)
**Quando usar:** você tem uma receita internacional (por exemplo, em padrão **UK** ou com fios importados) e quer padronizá-la em **US (CYC)** com explicações em português brasileiro, auditoria matemática e fios disponíveis no Brasil.

1. Envie o texto ou imagem ao agente:
   > *"Adapte esta receita (padrão UK) para o Padrão US (CYC) usando `base/glossario_oficial.md`, mantenha as instruções em português, sugira um fio equivalente do catálogo brasileiro, salve em `receitas/gorro_inverno/` e audite todas as carreiras."*
2. O agente converte a terminologia sem ambiguidade UK/US, adapta o material para fios BR e valida as contagens com o auditor. *(Se a receita de referência já estiver em PT-BR, o agente preserva o padrão PT-BR automaticamente.)*

---

### Caso de Uso 6: Prototipagem Física e Promoção para Nível 3
**Quando usar:** você finalizou a confecção física da peça e quer registrar medidas reais, consumo exato e ajustes práticos no seu acervo.

1. Anote durante a confecção:
   - Medidas finais após arremate/bloqueio;
   - Peso ou quantidade real de novelos consumidos;
   - Eventuais carreiras extras ou ajustes feitos na prática.
2. Retorne ao agente para fechar o ciclo:
   > *"Finalizei a peça de `receitas/granny_heart/granny_heart.md`. Ficou com 9,8 × 9,8 cm após bloqueio com agulha 1,75 mm e gastou 11 g de Cléa 1000 no total. Atualize a receita com esses dados reais, reaudite e promova para Nível 3."*
3. A receita passa a integrar seu acervo pessoal como **Nível 3 — Prototipada e Validada**.

---

### Caso de Uso 7: Auditoria e Geração Avulsa de Gráfico (Apenas CLI)
**Quando usar:** você escreveu ou editou manualmente um arquivo `.md` ou `.txt` e quer conferir a matemática das carreiras e gerar o gráfico técnico sem acionar a IA.

```bash
# Auditar matemática das carreiras
python3 scripts/auditor_receita_croche.py --catalogo base/catalogo_fios_br.json auditar receitas/minha_receita/minha_receita.md

# Gerar gráfico vetorial SVG + imagem PNG na mesma pasta
python3 scripts/gerador_grafico_croche.py receitas/minha_receita/minha_receita.md --png
```

---

## Convenções de Notação Reconhecidas pelo Auditor

O comando `auditar` valida receitas escritas tanto no **Padrão US (CYC)** (padrão principal) quanto no **Padrão Brasileiro (PT-BR)** — e reprova automaticamente receitas que misturem siglas dos dois padrões:

- **Prefixo da carreira:**
  - **US:** `Rnd 1:`, `Round 1:`, `Row 1:`, `R1:` ou intervalos constantes como `Rnd 5-7:` / `Row 5 to 7:`.
  - **PT-BR:** `Carr. 1:`, `Carreira 1:`, `Volta 1:`, `V. 1:` ou intervalos constantes como `Carr. 5 a 7:`.
- **Contagem final obrigatória:** `(N sts)`, `(N sc)`, `(N pontos)`, `(N pts)` ou `(N)` ao final da linha.
- **Pontos suportados:**
  - **US:** `sc`, `hdc`, `dc`, `tr`, `dtr`, `sl st`, `ch`, `inc`, `inc3`, `dec`, `inv dec`, `sc2tog`, `hdc2tog`, `dc2tog`, `sc3tog`, `sk N` / `skip N`.
  - **PT-BR:** `pb`, `mpa`, `pa`, `pad`, `pat`, `pbx`, `corr`, `aum`, `aum-pb`, `aum-mpa`, `aum-pa`, `aumT`, `dim`, `dim-pb`, `dim-mpa`, `dim-pa`, `dimT`, `pule N` / `pul N`.
- **Repetições:** `(1 sc, 1 inc) x 6`, `6 x (1 sc, 1 inc)` ou colchetes `[ ... ]`.
- **Início circular:** `MR`, `magic ring`, `anel mágico` ou `AM` (zera a base consumida na primeira carreira).
- **Modificadores reconhecidos (ignorados na contagem):** `BLO`, `FLO`, `in BLO`, `in FLO`, `AT`, `AF`, `alça de trás`, `alça da frente`, `in spiral`, `em espiral`, `join with sl st`, `feche com 1 pbx`, `ch 1, turn`, `subir N corr`, `turn`, `vire`.
- **Correntinhas de subida (obrigatório na documentação):** toda receita deve declarar explicitamente antes das voltas se `ch`/`corr` de subida **contam ou não contam** como 1º ponto e onde fechar com `sl st`/`pbx`.
- **Formatação Markdown:** mantenha **uma linha em branco (duas quebras de linha)** entre cada volta/carreira para garantir que cada linha apareça separada nos visualizadores Markdown.

Exemplo de bloco válido (Padrão US):

```markdown
### Corpo (em espiral)

Rnd 1: 6 sc in MR (6 sts)

Rnd 2: 6 inc (12 sts)

Rnd 3: (1 sc, 1 inc) x 6 (18 sts)

Rnd 4: 1 sc, 1 inc, (2 sc, 1 inc) x 5, 1 sc (24 sts)

Rnd 5-7: 24 sc (24 sts)
```

Exemplo equivalente (ressalva PT-BR):

```markdown
### Corpo (em espiral)

Carr. 1: 6 pb no anel mágico (6 pontos)

Carr. 2: 6 aum (12 pontos)

Carr. 3: (1 pb, 1 aum) x 6 (18 pontos)

Carr. 4: 1 pb, 1 aum, (2 pb, 1 aum) x 5, 1 pb (24 pontos)

Carr. 5 a 7: 24 pb (24 pontos)
```

---

## Dicas de Uso

- **Não pule a amostra (gauge)** em vestuário e bolsas — pequenas variações de tensão se multiplicam em peças grandes.
- **Uso complementar no celular (opcional):** para triagem rápida fora do computador (ex.: identificar um ponto ou estimar metragem), é possível carregar o prompt de `GEMINI.md` e os 4 arquivos de `base/` em um Gem no Gemini e depois trazer a referência para a oficina local para geração auditada.
- **Expansão do catálogo:** novos fios podem ser adicionados diretamente em [`base/catalogo_fios_br.json`](base/catalogo_fios_br.json) seguindo o mesmo esquema de campos (`id`, `nome`, `marca`, `composicao`, `tex`, `categoria_cyc`, `peso_g`, `metragem_m`, `agulha_croche_mm`, `indicacoes`, `equivalentes`).
