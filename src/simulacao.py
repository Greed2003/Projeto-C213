from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .identificacao import IdentificacaoFOPDT
from .sintonia import PIDParametros

try:
    import control as ctrl
except ImportError:
    ctrl = None


@dataclass
class MetricasResposta:
    tempo_subida: float
    tempo_acomodacao: float
    overshoot: float
    pico: float
    tempo_pico: float
    erro_regime: float
    valor_final: float


def _exigir_control():
    if ctrl is None:
        raise ImportError("A biblioteca python-control não está instalada. Execute: pip install -r requirements.txt")

"Atraso por Padé."
def planta_com_pade(ident: IdentificacaoFOPDT, ordem_pade: int = 1):
    _exigir_control()
    planta_sem_atraso = ctrl.TransferFunction([ident.k], [ident.tau, 1])
    if ident.theta > 0:
        num_delay, den_delay = ctrl.pade(ident.theta, ordem_pade)
        atraso = ctrl.TransferFunction(num_delay, den_delay)
        return ctrl.series(atraso, planta_sem_atraso)
    return planta_sem_atraso

"Monta o controlador PID na forma paralela."
def controlador_pid(pid: PIDParametros):
    _exigir_control()
    if pid.Ti <= 0:
        # Controlador PD/P sem integral.
        return ctrl.TransferFunction([pid.Kp * pid.Td, pid.Kp], [1])
    return ctrl.TransferFunction([pid.Kp * pid.Td, pid.Kp, pid.Kp / pid.Ti], [1, 0])

"Retorna a função de transferência em malha fechada."
def malha_fechada_transferencia(ident: IdentificacaoFOPDT, pid: PIDParametros, ordem_pade: int = 1):
    _exigir_control()
    planta = planta_com_pade(ident, ordem_pade=ordem_pade)
    controlador = controlador_pid(pid)
    return ctrl.feedback(ctrl.series(controlador, planta), 1)

"Calcula os polos da malha fechada para verificar estabilidade."
def polos_malha_fechada(ident: IdentificacaoFOPDT, pid: PIDParametros, ordem_pade: int = 1) -> np.ndarray:
    _exigir_control()
    malha = malha_fechada_transferencia(ident, pid, ordem_pade=ordem_pade)
    if hasattr(ctrl, "poles"):
        return np.asarray(ctrl.poles(malha), dtype=complex)
    return np.asarray(ctrl.pole(malha), dtype=complex)

"Verifica estabilidade pela posição dos polos da malha fechada."
def verificar_estabilidade(ident: IdentificacaoFOPDT, pid: PIDParametros, ordem_pade: int = 1) -> tuple[bool, np.ndarray]:

    polos = polos_malha_fechada(ident, pid, ordem_pade=ordem_pade)
    estavel = bool(np.all(np.real(polos) < 0))
    return estavel, polos

"Simula a resposta ao degrau em malha fechada."
def resposta_malha_fechada(ident: IdentificacaoFOPDT, pid: PIDParametros, setpoint: float = 1.0, tempo_final: float | None = None, ordem_pade: int = 1):
    _exigir_control()
    malha = malha_fechada_transferencia(ident, pid, ordem_pade=ordem_pade)
    if tempo_final is None:
        tempo_final = max(ident.tempo_degrau + 8 * ident.tau + 4 * ident.theta, 100)
    tempo = np.linspace(0, tempo_final, 1200)
    t, y = ctrl.step_response(malha * setpoint, T=tempo)
    return np.asarray(t), np.asarray(y), malha

"Resposta analítica em malha aberta do modelo FOPDT identificado."
def resposta_malha_aberta_modelo(ident: IdentificacaoFOPDT, amplitude_entrada: float, tempo_final: float | None = None):
    if tempo_final is None:
        tempo_final = max(8 * ident.tau + 4 * ident.theta, 100)
    tempo = np.linspace(0, tempo_final, 1200)
    y = np.zeros_like(tempo)
    ativo = tempo >= ident.theta
    y[ativo] = ident.k * amplitude_entrada * (1 - np.exp(-(tempo[ativo] - ident.theta) / ident.tau))
    return tempo, y

"Calcula tr, ts, Mp e erro em regime permanente."
def calcular_metricas(tempo: np.ndarray, saida: np.ndarray, setpoint: float) -> MetricasResposta:
    tempo = np.asarray(tempo, dtype=float)
    saida = np.asarray(saida, dtype=float)
    valor_final = float(saida[-1])
    erro_regime = float(setpoint - valor_final)

    alvo_10 = 0.1 * setpoint
    alvo_90 = 0.9 * setpoint

    def primeiro_tempo_acima(alvo: float):
        if setpoint >= 0:
            idx = np.where(saida >= alvo)[0]
        else:
            idx = np.where(saida <= alvo)[0]
        return float(tempo[idx[0]]) if len(idx) else float("nan")

    t10 = primeiro_tempo_acima(alvo_10)
    t90 = primeiro_tempo_acima(alvo_90)
    tempo_subida = t90 - t10 if np.isfinite(t10) and np.isfinite(t90) else float("nan")

    pico_idx = int(np.argmax(saida))
    pico = float(saida[pico_idx])
    tempo_pico = float(tempo[pico_idx])
    overshoot = max(0.0, (pico - setpoint) / setpoint * 100.0) if abs(setpoint) > 1e-12 else 0.0

    banda = 0.02 * abs(setpoint)
    fora = np.where(np.abs(saida - setpoint) > banda)[0]
    if len(fora) == 0:
        tempo_acomodacao = float(tempo[0])
    elif fora[-1] >= len(tempo) - 1:
        tempo_acomodacao = float("nan")
    else:
        tempo_acomodacao = float(tempo[fora[-1] + 1])

    return MetricasResposta(tempo_subida, tempo_acomodacao, overshoot, pico, tempo_pico, erro_regime, valor_final)

"Formata polos para exibição na interface."
def formatar_polos(polos: np.ndarray) -> str:
    partes = []
    for p in polos:
        sinal = "+" if p.imag >= 0 else "-"
        partes.append(f"{p.real:.4f}{sinal}{abs(p.imag):.4f}j")
    return ", ".join(partes)
