# Projeto C213 - Identificação de Sistemas e Controle PID

Este projeto foi desenvolvido para a disciplina de **Sistemas Embarcados (C213)**, com o objetivo de criar uma aplicação para identificar um sistema a partir de dados experimentais e depois aplicar técnicas de sintonia de controlador PID.

A ideia principal é carregar um dataset `.mat`, identificar o modelo aproximado da planta térmica e comparar o comportamento do sistema com controle PID em malha fechada.

O projeto foi feito em **Python**, usando **PyQt5** para a interface gráfica e um arquivo `.ui` criado no **Qt Designer**.

---

## Objetivo do projeto

O objetivo do trabalho é desenvolver uma IHM simples para:

* carregar o dataset experimental do Grupo 8;
* visualizar os dados de entrada e saída;
* identificar o modelo FOPDT da planta;
* calcular os parâmetros `k`, `tau` e `theta`;
* comparar os métodos de identificação Smith e Sundaresan;
* calcular o EQM de cada método;
* escolher o melhor modelo identificado;
* aplicar sintonia PID pelos métodos do Grupo 8;
* simular a resposta em malha aberta e malha fechada;
* visualizar métricas como tempo de subida, tempo de acomodação, overshoot e erro em regime permanente.

---

## Métodos utilizados

Como o projeto é do **Grupo 8**, os métodos de sintonia usados foram:

* **CHR com 20% de sobresinal**
* **Cohen-Coon (CC)**

Também foi adicionada a opção de sintonia manual, onde o usuário pode colocar os valores de `Kp`, `Ti` e `Td`. Nesse caso, o programa verifica se a malha fechada fica estável antes de mostrar a resposta.

---

## Identificação do sistema

A identificação foi feita considerando um modelo de primeira ordem com atraso de transporte, conhecido como FOPDT:

```text
G(s) = k / (tau*s + 1) * e^(-theta*s)
```

Onde:

* `k` é o ganho estático;
* `tau` é a constante de tempo;
* `theta` é o atraso de transporte.

Foram implementados dois métodos de identificação:

* **Smith**
* **Sundaresan**

Depois disso, o programa calcula o EQM de cada modelo e indica qual método ficou melhor para o dataset usado.

---

## Interface gráfica

A interface foi feita com **PyQt5** e **Qt Designer**.

Ela possui as seguintes abas:

### Início

Mostra uma explicação geral do projeto e do fluxo da aplicação.

### Identificação

Permite carregar o dataset `.mat`, visualizar os dados experimentais e calcular os parâmetros do modelo identificado.

### Controle PID

Permite escolher o método de sintonia, simular o controlador e ver as métricas da resposta.

### Gráficos

Mostra gráficos comparativos das respostas do sistema.

### Bases usadas

Mostra quais materiais e arquivos foram usados como base para o desenvolvimento do projeto.

---

## Estrutura do projeto

```text
c213_pid_grupo8_pyqt5/
│
├── main.py
├── requirements.txt
├── README.md
├── BASES_USADAS.md
│
├── data/
│   └── Dataset_Grupo8_c213.mat
│
├── src/
│   ├── __init__.py
│   ├── identificacao.py
│   ├── sintonia.py
│   └── simulacao.py
│
├── ui/
│   └── main_window.ui
│
└── exports/
```

---

## Principais arquivos

### `main.py`

É o arquivo principal do projeto. Ele carrega a interface `.ui`, conecta os botões e chama as funções de identificação, sintonia e simulação.

### `src/identificacao.py`

Contém a parte de carregamento do dataset e identificação do sistema. Foi adaptado para trabalhar com o dataset do Grupo 8.

### `src/sintonia.py`

Contém os cálculos dos métodos de sintonia PID usados no projeto.

### `src/simulacao.py`

Contém as funções de simulação da resposta do sistema, cálculo das métricas e verificação de estabilidade.

### `ui/main_window.ui`

Arquivo da interface criado no Qt Designer. Ele define a estrutura visual da aplicação.

---

## Como instalar

Primeiro, é recomendado criar um ambiente virtual:

```bash
python -m venv .venv
```

Depois, ative o ambiente virtual.

No Windows:

```bash
.venv\Scripts\activate
```

Depois instale as dependências:

```bash
pip install -r requirements.txt
```

---

## Como executar

Para abrir a aplicação, rode:

```bash
python main.py
```

---

## Dependências principais

O projeto usa principalmente:

* Python 3.9 ou superior;
* PyQt5;
* NumPy;
* SciPy;
* Matplotlib;
* python-control.

---

## Como usar a aplicação

1. Abra o programa com `python main.py`.
2. Vá até a aba **Identificação**.
3. Carregue o arquivo `Dataset_Grupo8_c213.mat`.
4. Clique para realizar a identificação do sistema.
5. Confira os valores de `k`, `tau`, `theta` e EQM.
6. Vá para a aba **Controle PID**.
7. Escolha o método de sintonia.
8. Clique para sintonizar e simular.
9. Analise o gráfico e as métricas da resposta.
10. Se quiser, exporte os gráficos para usar no relatório ou apresentação.

---

## Observações sobre o dataset

O dataset usado neste projeto está na pasta:

```text
data/Dataset_Grupo8_c213.mat
```

Ele não deve ser editado manualmente, porque é um arquivo binário do MATLAB. O programa lê esse arquivo automaticamente usando Python.

---

## Bases usadas no desenvolvimento

O projeto foi desenvolvido com base nos materiais fornecidos na disciplina, principalmente:

* guia do projeto PID;
* aulas de sistemas de primeira ordem;
* aulas de atraso de transporte;
* materiais de sintonia PID;
* exemplos em MATLAB;
* exemplos de importação de dados `.mat`.

---

## Resultados esperados

Ao final da execução, o programa deve permitir comparar os métodos de sintonia e observar como cada um influencia a resposta do sistema.

Com isso, é possível analisar:

* rapidez da resposta;
* overshoot;
* tempo de acomodação;
* erro em regime permanente;
* estabilidade da malha fechada.

Essas informações ajudam a entender melhor o comportamento do controlador PID aplicado ao sistema identificado.

---

## Integrantes

Grupo 8 - C213

Igor Olivio