# Regras Matemáticas de Modelagem em Crochê (`regras_modelagem.md`)

Este documento define as fórmulas obrigatórias para cálculo de amostra, geometria plana, volumes 3D e modelagem de vestuário. Toda receita gerada deve obedecer a estas regras antes da validação matemática.

---

## 1. Conversão de Amostra (Gauge)

A amostra é a ponte entre a medida em centímetros e a contagem de pontos. Sem amostra, qualquer medida é apenas estimativa.

* **Amostra padrão:** Tecer um quadrado de $15 \times 15\text{ cm}$ no ponto principal da peça e medir os $10 \times 10\text{ cm}$ centrais (eliminando distorções de borda).
* **Densidade horizontal ($P_{cm}$):**
  $$P_{cm} = \frac{\text{Pontos em } 10\text{ cm}}{10}$$
* **Densidade vertical ($C_{cm}$):**
  $$C_{cm} = \frac{\text{Carreiras em } 10\text{ cm}}{10}$$
* **Cálculo de pontos para largura alvo ($L$):**
  $$P_{\text{alvo}} = \text{arredondar}(L \times P_{cm})$$
  *Regra de ajuste:* Se o ponto fantasia exigir múltiplo $M$ com acréscimo $K$ (ex.: múltiplo de $3 + 2$), ajustar $P_{\text{alvo}}$ para o valor válido mais próximo.
* **Cálculo de carreiras para altura alvo ($A$):**
  $$C_{\text{alvo}} = \text{arredondar}(A \times C_{cm})$$
* **Ajuste de tensão:** Se a amostra real tiver **mais pontos** em $10\text{ cm}$ que a receita (ponto apertado), subir $0{,}5\text{ mm}$ na agulha. Se tiver **menos pontos** (ponto frouxo), descer $0{,}5\text{ mm}$.

---

## 2. Círculo Plano (Regra do $\pi$)

Para um círculo permanecer plano, a circunferência deve crescer proporcionalmente à altura da carreira ($2\pi \cdot \frac{\text{altura}}{\text{largura}}$).

### Incremento Padrão por Ponto ($\Delta P$)

| Ponto | Sigla | Pontos iniciais / Incremento por carreira ($\Delta P$) | Total na carreira $n$ ($T_n$) |
| :--- | :--- | :--- | :--- |
| Ponto Baixo | `pb` | 6 | $6n$ |
| Meio Ponto Alto | `mpa` | 8 a 10 (padrão: 8 ou 9) | $8n$ ou $9n$ |
| Ponto Alto | `pa` | 12 | $12n$ |
| Ponto Alto Duplo | `pad` | 16 a 18 | $16n$ ou $18n$ |

### Progressão das Carreiras
* **Carr. 1:** $\Delta P$ pontos no anel mágico.
* **Carr. 2:** $\Delta P$ aumentos ($2 \times \Delta P$ pontos).
* **Carr. $n$ ($n \ge 3$):** $[(n - 2)\text{ pontos}, 1\text{ aum}] \times \Delta P$.

### Aumentos Desencontrados (Círculo Perfeito)
Alinhar aumentos em todas as carreiras cria um polígono (ex.: hexágono em `pb`). Para manter o formato circular perfeito, **divida o primeiro bloco de pontos normais ao meio nas carreiras pares** ($n \ge 4$):
* *Padrão (hexagonal):* `(2 pb, 1 aum) x 6`
* *Desencontrado (circular):* `1 pb, 1 aum, (2 pb, 1 aum) x 5, 1 pb`

### Diagnóstico de Distorção
* **Embabadando (bordas onduladas):** Excesso de pontos. *Correção:* Intercalar 1 carreira sem aumentos ou reduzir $\Delta P$.
* **Encanoando (virando tigela):** Falta de pontos. *Correção:* Aumentar $\Delta P$ ou usar agulha $0{,}5\text{ mm}$ maior.

---

## 3. Esferas e Volumes 3D (Amigurumi)

A construção padrão de esferas utiliza `pb` em espiral contínua com $\Delta P = 6$.

### Estrutura de uma Esfera Perfeita
Defina $n$ como o número da última carreira de aumentos (ex.: $n = 6 \rightarrow 36\text{ pb}$):

1. **Zona de Aumentos (Calota Superior):** Carreiras $1$ até $n$ (termina com $6n$ pontos).
2. **Zona Reta (Equador):** Carreiras sem aumentos mantendo $6n$ pontos:
   * `pb` em **X** (ponto cruzado, mais baixo): $n$ carreiras retas.
   * `pb` em **V** (tradicional, mais alto): $n - 1$ ou $n - 2$ carreiras retas.
3. **Zona de Diminuições (Calota Inferior):** Espelho exato da zona de aumentos, iniciando em $[(n - 2)\text{ pb}, 1\text{ dim}] \times 6$ até chegar em `6 dim` (6 pontos). Finalizar com anel mágico invertido.

### Formas 3D Derivadas
* **Cilindro (cestos, braços, pernas):** Fazer círculo plano até o diâmetro desejado $\rightarrow$ 1 carreira em `BLO` (alça de trás) sem aumentos para marcar a quina $\rightarrow$ carreiras retas até a altura desejada.
* **Cone (chapéus, focinhos):** Reduzir a taxa de aumento para $+3$ pontos por carreira, ou aplicar $+6$ pontos apenas a cada 2 ou 3 carreiras.
* **Base Oval (solas, fundos de bolsas):** Iniciar com $C$ correntinhas. Trabalhar os dois lados da correntinha colocando $3\text{ pb}$ em cada extremidade. Nas carreiras seguintes, manter 6 aumentos por volta, divididos igualmente nas duas curvas (3 aumentos em cada ponta).

---

## 4. Modelagem de Vestuário

### A. Cavas (Construção Plana: Frente e Costas)
* **Profundidade da cava ($H_{\text{cava}}$):** Referência de $18\text{ cm}$ a $24\text{ cm}$ (adulto P ao GG), ou estimativa:
  $$H_{\text{cava}} \approx \frac{\text{Circunferência do Busto}}{6} + 5\text{ cm}$$
* **Recuo lateral da cava ($L_{\text{cava}}$):** Descontar de $10\%$ a $15\%$ da largura da frente/costas de **cada lado** (típico: $4\text{ cm}$ a $7\text{ cm}$ por lado).
* **Curva de diminuição (Regra 3-2-1):**
  1. Na 1ª carreira da cava, pular/caminhar com `pbx` sobre **50%** dos pontos a descontar.
  2. Nas carreiras seguintes, diminuir gradualmente (ex.: $-2$ pontos, depois $-1$ ponto por carreira) até atingir o total de $L_{\text{cava}}$.
  3. Seguir reto até completar $H_{\text{cava}}$.

### B. Decote Redondo
* **Profundidade típica:** $7\text{ cm}$ a $10\text{ cm}$ na frente; $2\text{ cm}$ a $3\text{ cm}$ nas costas.
* **Execução:** Dividir os pontos da largura do decote em 3 partes. Arrematar o terço central de uma só vez e trabalhar cada ombro separadamente, diminuindo na borda interna (padrão 3-2-1) até atingir a largura final do ombro.

### C. Construção Raglan (Top-Down)
* **Base:** Correntinha inicial com a medida da circunferência do decote (deve passar pela cabeça se não houver abertura/botões).
* **Divisão dos pontos** (subtraindo os 4 pontos reservados para os cantos/quinas):
  * **Frente:** $30\%$ a $33\%$
  * **Costas:** $30\%$ a $33\%$
  * **Cada Manga:** $17\%$ a $20\%$
* **Crescimento:** Em cada um dos 4 cantos, fazer aumento de $+2$ pontos por carreira (ex.: `1 pa, 2 corr, 1 pa` no mesmo espaço), gerando $+8$ pontos por volta.
* **Separação das mangas:** Parar os aumentos quando a altura da pala atingir $H_{\text{cava}}$ e a largura da frente + costas (somada a eventuais correntinhas extras sob a axila) igualar a circunferência do busto + folga de vestibilidade.