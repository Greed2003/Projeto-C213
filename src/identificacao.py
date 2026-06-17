from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict

import numpy as np
from scipy import io

"Dados tratados do Dataset_Grupo8_c213.mat."
@dataclass
class DadosProcesso:

    tempo: np.ndarray
    entrada: np.ndarray
    saida: np.ndarray
    nome: str = "Dataset_Grupo8_c213.mat"

"Parâmetros do modelo FOPDT."
@dataclass
class IdentificacaoFOPDT:

    metodo: str
    k: float
    tau: float
    theta: float
    eqm: float
    tempo_degrau: float
    entrada_inicial: float
    entrada_final: float
    saida_inicial: float
    saida_final: float

    @property
    def descricao(self) -> str:
        return (
            f"{self.metodo}: k={self.k:.4f}, tau={self.tau:.4f}, "
            f"theta={self.theta:.4f}, EQM={self.eqm:.6f}"
        )

"Converte matriz/vetor do MATLAB para vetor numpy 1D."
def _vetor(x: Any) -> np.ndarray:
    return np.asarray(x, dtype=float).squeeze()

"Carregamento do Dataset."
def carregar_mat(caminho_ou_buffer: Any, nome: str = "Dataset_Grupo8_c213.mat") -> DadosProcesso:
    mat = io.loadmat(caminho_ou_buffer)

    dados_entrada = np.asarray(mat["dados_entrada"], dtype=float)
    dados_saida = np.asarray(mat["dados_saida"], dtype=float)

    if dados_entrada.ndim != 2 or dados_entrada.shape[1] < 2:
        raise ValueError("A variável 'dados_entrada' deve ter duas colunas: tempo e entrada.")

    if dados_saida.ndim != 2 or dados_saida.shape[1] < 2:
        raise ValueError("A variável 'dados_saida' deve ter duas colunas: tempo e saída.")

    tempo = _vetor(dados_entrada[:, 0])
    entrada = _vetor(dados_entrada[:, 1])
    saida = _vetor(dados_saida[:, 1])

    return DadosProcesso(
        tempo=tempo,
        entrada=entrada,
        saida=saida,
        nome=nome,
    )

"Detecta o índice em que o degrau de entrada acontece."
def detectar_degrau(tempo: np.ndarray, entrada: np.ndarray) -> int:
    variacao = np.abs(np.diff(entrada))

    if len(variacao) == 0 or np.max(variacao) == 0:
        raise ValueError("Não foi possível detectar degrau na entrada do Dataset")

    return int(np.argmax(variacao) + 1)

"Calcula média de um trecho do vetor com limites seguros."
def _media(vetor: np.ndarray, inicio: int, fim: int) -> float:
    inicio = max(0, inicio)
    fim = max(inicio + 1, fim)
    return float(np.mean(vetor[inicio:fim]))

"Retorna, por interpolação, o primeiro instante em que a resposta cruza o alvo."
def _tempo_cruzamento(tempo_rel: np.ndarray, resposta: np.ndarray, alvo: float) -> float:
    if alvo >= 0:
        indices = np.where(resposta >= alvo)[0]
    else:
        indices = np.where(resposta <= alvo)[0]

    if len(indices) == 0:
        return float(tempo_rel[-1])

    idx = int(indices[0])

    if idx == 0:
        return float(tempo_rel[0])

    t0 = float(tempo_rel[idx - 1])
    t1 = float(tempo_rel[idx])
    y0 = float(resposta[idx - 1])
    y1 = float(resposta[idx])

    if abs(y1 - y0) < 1e-12:
        return t1

    return float(t0 + (alvo - y0) * (t1 - t0) / (y1 - y0))

"Simula a resposta FOPDT ao degrau do Dataset."
def simular_fopdt_analitico(
    tempo: np.ndarray,
    entrada: np.ndarray,
    ident: IdentificacaoFOPDT,
) -> np.ndarray:
    tempo_rel = tempo - ident.tempo_degrau
    delta_u = ident.entrada_final - ident.entrada_inicial

    y_modelo = np.ones_like(tempo, dtype=float) * ident.saida_inicial
    indices_ativos = tempo_rel >= ident.theta

    y_modelo[indices_ativos] = ident.saida_inicial + ident.k * delta_u * (
        1.0 - np.exp(-(tempo_rel[indices_ativos] - ident.theta) / ident.tau)
    )

    return y_modelo

"Calcula o erro quadrático médio usado para comparar os métodos."
def calcular_eqm(y_real: np.ndarray, y_modelo: np.ndarray) -> float:
    y_real = np.asarray(y_real, dtype=float)
    y_modelo = np.asarray(y_modelo, dtype=float)
    return float(np.sqrt(np.mean((y_modelo - y_real) ** 2)))

"Identifica o modelo FOPDT do Dataset por Smith e Sundaresan."
def identificar(dados: DadosProcesso) -> Dict[str, IdentificacaoFOPDT]:
    tempo = dados.tempo
    entrada = dados.entrada
    saida = dados.saida

    idx_degrau = detectar_degrau(tempo, entrada)
    tempo_degrau = float(tempo[idx_degrau])

    saida_inicial = _media(saida, 0, idx_degrau)
    entrada_inicial = _media(entrada, 0, idx_degrau)

    pontos_final = max(10, int(0.10 * len(saida)))
    saida_final = float(np.mean(saida[-pontos_final:]))
    entrada_final = float(np.mean(entrada[-pontos_final:]))

    delta_y = saida_final - saida_inicial
    delta_u = entrada_final - entrada_inicial

    if abs(delta_u) < 1e-12:
        raise ValueError("A amplitude do degrau do Dataset é nula.")

    k = delta_y / delta_u

    tempo_rel = tempo - tempo_degrau
    resposta = saida - saida_inicial

    def tempo_percentual(percentual: float) -> float:
        return _tempo_cruzamento(tempo_rel, resposta, percentual * delta_y)

    identificacoes = {}

    t1 = tempo_percentual(0.283)
    t2 = tempo_percentual(0.632)
    tau = 1.5 * (t2 - t1)
    theta = max(0.0, t2 - tau)

    smith = IdentificacaoFOPDT(
        metodo="Smith",
        k=k,
        tau=tau,
        theta=theta,
        eqm=0.0,
        tempo_degrau=tempo_degrau,
        entrada_inicial=entrada_inicial,
        entrada_final=entrada_final,
        saida_inicial=saida_inicial,
        saida_final=saida_final,
    )

    y_smith = simular_fopdt_analitico(tempo, entrada, smith)
    smith.eqm = calcular_eqm(saida, y_smith)
    identificacoes["Smith"] = smith

    t1 = tempo_percentual(0.353)
    t2 = tempo_percentual(0.853)
    tau = (2.0 / 3.0) * (t2 - t1)
    theta = max(0.0, 1.3 * t1 - 0.29 * t2)

    sundaresan = IdentificacaoFOPDT(
        metodo="Sundaresan",
        k=k,
        tau=tau,
        theta=theta,
        eqm=0.0,
        tempo_degrau=tempo_degrau,
        entrada_inicial=entrada_inicial,
        entrada_final=entrada_final,
        saida_inicial=saida_inicial,
        saida_final=saida_final,
    )

    y_sundaresan = simular_fopdt_analitico(tempo, entrada, sundaresan)
    sundaresan.eqm = calcular_eqm(saida, y_sundaresan)
    identificacoes["Sundaresan"] = sundaresan

    return identificacoes

"Retorna a identificação com menor EQM."
def melhor_identificacao(resultados: Dict[str, IdentificacaoFOPDT]) -> IdentificacaoFOPDT:
    return min(resultados.values(), key=lambda resultado: resultado.eqm)