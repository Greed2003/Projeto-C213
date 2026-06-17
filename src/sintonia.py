from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class PIDParametros:
    metodo: str
    Kp: float
    Ti: float
    Td: float

    @property
    def Ki(self) -> float:
        return self.Kp / self.Ti if self.Ti and self.Ti > 0 else 0.0

    @property
    def Kd(self) -> float:
        return self.Kp * self.Td

"CHR com 20% de sobrevalor, problema servo."
def chr_com_sobresinal(k: float, tau: float, theta: float) -> PIDParametros:
    if k <= 0 or tau <= 0 or theta <= 0:
        raise ValueError("Parâmetros inválidos para CHR: k, tau e theta devem ser positivos.")
    return PIDParametros(
        metodo="CHR com 20% de sobresinal",
        Kp=0.95 * tau / (k * theta),
        Ti=1.357 * tau,
        Td=0.473 * theta,
    )

"Sintonia Cohen-Coon para PID."
def cohen_coon(k: float, tau: float, theta: float) -> PIDParametros:
    if k <= 0 or tau <= 0 or theta <= 0:
        raise ValueError("Parâmetros inválidos para Cohen-Coon: k, tau e theta devem ser positivos.")
    razao = theta / tau
    return PIDParametros(
        metodo="Cohen-Coon (CC)",
        Kp=(tau / (k * theta)) * ((16 * tau + 3 * theta) / (12 * tau)),
        Ti=theta * ((32 + 6 * razao) / (13 + 8 * razao)),
        Td=(4 * theta) / (11 + 2 * razao),
    )

"Modo manual: os parâmetros são informados pelo usuário na interface."
def manual(Kp: float, Ti: float, Td: float) -> PIDParametros:
    return PIDParametros("Manual", float(Kp), float(Ti), float(Td))


def obter_parametros(metodo: str, k: float, tau: float, theta: float, Kp: float = 1.0, Ti: float = 1.0, Td: float = 0.0) -> PIDParametros:
    if metodo == "CHR com 20% de sobresinal":
        return chr_com_sobresinal(k, tau, theta)
    if metodo == "Cohen-Coon (CC)":
        return cohen_coon(k, tau, theta)
    if metodo == "Manual":
        return manual(Kp, Ti, Td)
    raise ValueError(f"Método de sintonia não implementado: {metodo}")
