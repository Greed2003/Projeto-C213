from __future__ import annotations
import sys
from pathlib import Path
import numpy as np

from PyQt5 import uic
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QMessageBox, QVBoxLayout,
    QTableWidgetItem
)

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

from src.identificacao import (
    carregar_mat, identificar, melhor_identificacao, simular_fopdt_analitico
)
from src.sintonia import obter_parametros
from src.simulacao import (
    resposta_malha_fechada, resposta_malha_aberta_modelo, calcular_metricas,
    verificar_estabilidade, formatar_polos
)

BASE_DIR = Path(__file__).resolve().parent
UI_FILE = BASE_DIR / "ui" / "main_window.ui"
DATASET_PADRAO = BASE_DIR / "data" / "Dataset_Grupo8_c213.mat"


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi(str(UI_FILE), self)

        self.dados = None
        self.resultados = {}
        self.melhor = None
        self.caminho_dataset = DATASET_PADRAO
        self.ultimo_resultado_controle = None

        self.fig_ident = Figure(figsize=(6, 4), tight_layout=True)
        self.canvas_ident = FigureCanvas(self.fig_ident)
        self.plot_ident_layout = QVBoxLayout(self.plotIdentWidget)
        self.plot_ident_layout.addWidget(NavigationToolbar(self.canvas_ident, self))
        self.plot_ident_layout.addWidget(self.canvas_ident)

        self.fig_control = Figure(figsize=(6, 4), tight_layout=True)
        self.canvas_control = FigureCanvas(self.fig_control)
        self.plot_control_layout = QVBoxLayout(self.plotControlWidget)
        self.plot_control_layout.addWidget(NavigationToolbar(self.canvas_control, self))
        self.plot_control_layout.addWidget(self.canvas_control)

        self.fig_graficos = Figure(figsize=(7, 4), tight_layout=True)
        self.canvas_graficos = FigureCanvas(self.fig_graficos)
        self.plot_graficos_layout = QVBoxLayout(self.plotGraficoWidget)
        self.plot_graficos_layout.addWidget(NavigationToolbar(self.canvas_graficos, self))
        self.plot_graficos_layout.addWidget(self.canvas_graficos)

        self._configurar_tabelas()
        self._configurar_bases()
        self._conectar_sinais()
        self._alternar_modo_sintonia()

        self.carregar_dataset(DATASET_PADRAO)
        self.atualizar_identificacao()

    def _configurar_tabelas(self):
        self.tableIdentificacao.setColumnCount(5)
        self.tableIdentificacao.setHorizontalHeaderLabels(["Método", "k", "tau [s]", "theta [s]", "EQM"])
        self.tableIdentificacao.setRowCount(0)

        self.tableComparacao.setColumnCount(10)
        self.tableComparacao.setHorizontalHeaderLabels([
            "Método", "Kp", "Ti", "Td", "Estável", "tr [s]", "ts [s]", "Mp [%]", "Erro MF", "Erro MA"
        ])
        self.tableComparacao.setRowCount(0)

    def _configurar_bases(self):
        self.textBases.setHtml("""
        <h2>Bases usadas no código</h2>
        <table border='1' cellspacing='0' cellpadding='5'>
        <tr><th>Parte</th><th>Arquivo-base</th><th>Aplicação</th></tr>
        <tr><td>Importação .mat</td><td>ImportarDados.py</td><td>scipy.io.loadmat</td></tr>
        <tr><td>Tratamento dos dados</td><td>ImportarDadosE.m, TratarDados1.m</td><td>padronização em Tempo, Degrau e Temperatura</td></tr>
        <tr><td>Ganho estático</td><td>GanhoEstatico.m</td><td>k = Δy/Δu</td></tr>
        <tr><td>Identificação</td><td>ConstanteTempo.m e guia PID</td><td>modelo FOPDT por Smith e Sundaresan</td></tr>
        <tr><td>Sintonia PID</td><td>SintoniaPID.m e Relatório de Sintonia</td><td>PID paralelo: (Kp*Td*s² + Kp*s + Kp/Ti)/s</td></tr>
        <tr><td>Métodos do Grupo 8</td><td>PROJETO_C213_PID.pdf</td><td>CHR com sobresinal + Cohen-Coon</td></tr>
        <tr><td>Interface</td><td>PROJETO_C213_PID.pdf</td><td>PyQt5 + arquivo .ui do Qt Designer</td></tr>
        <tr><td>Estabilidade manual</td><td>PROJETO_C213_PID.pdf + aulas de controle</td><td>checa polos antes da simulação manual</td></tr>
        </table>
        """)

    def _conectar_sinais(self):
        self.btnCarregar.clicked.connect(self.escolher_dataset)
        self.btnIdentificar.clicked.connect(self.atualizar_identificacao)
        self.comboMetodoIdent.currentTextChanged.connect(self.atualizar_campos_identificacao)
        self.comboModeloControle.currentTextChanged.connect(self.atualizar_setpoint_padrao)
        self.radioMetodo.toggled.connect(self._alternar_modo_sintonia)
        self.radioManual.toggled.connect(self._alternar_modo_sintonia)
        self.btnSintonizar.clicked.connect(self.sintonizar_e_simular)
        self.btnCompararMetodos.clicked.connect(self.atualizar_graficos_comparativos)
        self.btnExportIdent.clicked.connect(lambda: self.exportar_figura(self.fig_ident, "identificacao_grupo8.png"))
        self.btnExportControl.clicked.connect(lambda: self.exportar_figura(self.fig_control, "controle_pid_grupo8.png"))
        self.btnExportGraficos.clicked.connect(lambda: self.exportar_figura(self.fig_graficos, "comparacao_metodos_grupo8.png"))

    def _alternar_modo_sintonia(self):
        manual = self.radioManual.isChecked()
        self.comboMetodoControle.setEnabled(not manual)
        self.editKpManual.setEnabled(manual)
        self.editTiManual.setEnabled(manual)
        self.editTdManual.setEnabled(manual)

    def escolher_dataset(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Selecionar dataset .mat", str(BASE_DIR / "data"), "Arquivos MATLAB (*.mat)"
        )
        if caminho:
            self.carregar_dataset(Path(caminho))
            self.atualizar_identificacao()

    def carregar_dataset(self, caminho: Path):
        try:
            self.dados = carregar_mat(str(caminho), nome=caminho.name)
            self.caminho_dataset = caminho
            self.statusLabel.setText(f"Status: dataset carregado: {caminho.name}")
        except Exception as exc:
            QMessageBox.critical(self, "Erro ao carregar dataset", str(exc))

    def atualizar_identificacao(self):
        if self.dados is None:
            return
        try:
            self.resultados = identificar(self.dados)
            self.melhor = melhor_identificacao(self.resultados)
            self._preencher_tabela_identificacao()
            self._preencher_combos_modelos()
            self.atualizar_campos_identificacao()
            self.plotar_identificacao()
            self.statusLabel.setText(f"Status: identificação concluída. Melhor método pelo menor EQM: {self.melhor.metodo}.")
            self.atualizar_graficos_comparativos()
        except Exception as exc:
            QMessageBox.critical(self, "Erro na identificação", str(exc))

    def _preencher_tabela_identificacao(self):
        self.tableIdentificacao.setRowCount(len(self.resultados))
        for row, (nome, res) in enumerate(self.resultados.items()):
            valores = [nome, f"{res.k:.6f}", f"{res.tau:.6f}", f"{res.theta:.6f}", f"{res.eqm:.6f}"]
            for col, valor in enumerate(valores):
                self.tableIdentificacao.setItem(row, col, QTableWidgetItem(valor))
        self.tableIdentificacao.resizeColumnsToContents()

    def _preencher_combos_modelos(self):
        nomes = list(self.resultados.keys())
        for combo in [self.comboMetodoIdent, self.comboModeloControle, self.comboModeloGrafico]:
            atual = combo.currentText()
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(nomes)
            if atual in nomes:
                combo.setCurrentText(atual)
            elif self.melhor is not None:
                combo.setCurrentText(self.melhor.metodo)
            combo.blockSignals(False)
        self.atualizar_setpoint_padrao()

    def _identificacao_selecionada(self):
        nome = self.comboModeloControle.currentText() or self.comboMetodoIdent.currentText()
        return self.resultados.get(nome, self.melhor)

    def _identificacao_grafico_selecionada(self):
        nome = self.comboModeloGrafico.currentText() or self.comboModeloControle.currentText()
        return self.resultados.get(nome, self.melhor)

    def atualizar_campos_identificacao(self):
        if not self.resultados:
            return
        nome = self.comboMetodoIdent.currentText()
        ident = self.resultados.get(nome, self.melhor)
        self.editK.setText(f"{ident.k:.6f}")
        self.editTau.setText(f"{ident.tau:.6f}")
        self.editTheta.setText(f"{ident.theta:.6f}")
        self.editEQM.setText(f"{ident.eqm:.6f}")

    def atualizar_setpoint_padrao(self):
        if not self.resultados:
            return
        ident = self._identificacao_selecionada()
        if ident is not None:
            self.editSetpoint.setValue(float(round(ident.saida_final, 3)))
            self.editSetpointGrafico.setValue(float(round(ident.saida_final, 3)))

    def plotar_identificacao(self):
        self.fig_ident.clear()
        ax = self.fig_ident.add_subplot(111)
        ax.plot(self.dados.tempo, self.dados.entrada, label="Entrada / Degrau", linewidth=1.2)
        ax.plot(self.dados.tempo, self.dados.saida, label="Saída real", linewidth=1.5)
        for nome, ident in self.resultados.items():
            y_modelo = simular_fopdt_analitico(self.dados.tempo, self.dados.entrada, ident)
            ax.plot(self.dados.tempo, y_modelo, label=f"Modelo {nome}", linewidth=1.2)
        ax.set_title("Dados experimentais e modelos FOPDT identificados")
        ax.set_xlabel("Tempo [s]")
        ax.set_ylabel("Amplitude")
        ax.grid(True)
        ax.legend()
        self.canvas_ident.draw()

    def sintonizar_e_simular(self):
        if not self.resultados:
            QMessageBox.warning(self, "Atenção", "Realize a identificação antes da sintonia.")
            return
        try:
            ident = self._identificacao_selecionada()
            setpoint = float(self.editSetpoint.value())
            ordem_pade = int(self.comboPade.currentText())

            if self.radioManual.isChecked():
                metodo = "Manual"
                Kp = float(self.editKpManual.value())
                Ti = float(self.editTiManual.value())
                Td = float(self.editTdManual.value())
            else:
                metodo = self.comboMetodoControle.currentText()
                Kp, Ti, Td = 1.0, 1.0, 0.0

            pid = obter_parametros(metodo, ident.k, ident.tau, ident.theta, Kp, Ti, Td)
            estavel, polos = verificar_estabilidade(ident, pid, ordem_pade=ordem_pade)
            self.labelEstabilidade.setText(f"Estabilidade: {'estável' if estavel else 'instável'} | Polos: {formatar_polos(polos)}")

            # BASE: PROJETO_C213_PID.pdf
            # No modo manual, o projeto deve verificar estabilidade antes da simulação.
            if self.radioManual.isChecked() and not estavel:
                QMessageBox.warning(
                    self,
                    "Sistema instável",
                    "Os parâmetros manuais deixam a malha fechada instável.\n"
                    f"Polos: {formatar_polos(polos)}\n\n"
                    "A simulação foi bloqueada para atender à verificação prévia de estabilidade."
                )
                return

            t_cl, y_cl, _ = resposta_malha_fechada(ident, pid, setpoint=setpoint, ordem_pade=ordem_pade)
            metricas = calcular_metricas(t_cl, y_cl, setpoint)
            t_ol, y_ol = resposta_malha_aberta_modelo(ident, amplitude_entrada=setpoint, tempo_final=float(t_cl[-1]))
            metricas_ol = calcular_metricas(t_ol, y_ol, setpoint)

            self.ultimo_resultado_controle = (t_cl, y_cl, t_ol, y_ol, setpoint, pid, metricas, metricas_ol, estavel)
            self._preencher_campos_pid(pid, metricas, metricas_ol)
            self._plotar_controle(t_cl, y_cl, t_ol, y_ol, setpoint, pid, metricas, metricas_ol)
        except Exception as exc:
            QMessageBox.critical(self, "Erro na sintonia/simulação", str(exc))

    def _preencher_campos_pid(self, pid, metricas, metricas_ol):
        self.editKp.setText(f"{pid.Kp:.6f}")
        self.editTi.setText(f"{pid.Ti:.6f}")
        self.editTd.setText(f"{pid.Td:.6f}")
        self.editKi.setText(f"{pid.Ki:.6f}")
        self.editKd.setText(f"{pid.Kd:.6f}")
        self.editTr.setText("--" if not np.isfinite(metricas.tempo_subida) else f"{metricas.tempo_subida:.4f} s")
        self.editTs.setText("não acomodou" if not np.isfinite(metricas.tempo_acomodacao) else f"{metricas.tempo_acomodacao:.4f} s")
        self.editMp.setText(f"{metricas.overshoot:.4f} %")
        self.editErroRegime.setText(f"{metricas.erro_regime:.6f}")
        self.editErroRegimeAberta.setText(f"{metricas_ol.erro_regime:.6f}")

    def _plotar_controle(self, t_cl, y_cl, t_ol, y_ol, setpoint, pid, metricas, metricas_ol):
        self.fig_control.clear()
        ax = self.fig_control.add_subplot(111)
        ax.plot(t_cl, y_cl, label=f"Malha fechada - {pid.metodo}", linewidth=1.6)
        ax.plot(t_ol, y_ol, "--", label=f"Malha aberta - erro final {metricas_ol.erro_regime:.2f}", linewidth=1.2)
        ax.axhline(setpoint, linestyle=":", label=f"SetPoint = {setpoint:.2f}")
        if np.isfinite(metricas.tempo_acomodacao):
            ax.axvline(metricas.tempo_acomodacao, linestyle=":", label=f"ts = {metricas.tempo_acomodacao:.2f}s")
        ax.scatter([metricas.tempo_pico], [metricas.pico], zorder=5, label=f"Pico = {metricas.pico:.2f}")
        ax.annotate(
            f"Mp={metricas.overshoot:.2f}%",
            xy=(metricas.tempo_pico, metricas.pico),
            xytext=(metricas.tempo_pico, metricas.pico * 1.05 if metricas.pico != 0 else 0.1),
            arrowprops=dict(arrowstyle="->"),
        )
        ax.set_title("Resposta ao degrau - Controle PID")
        ax.set_xlabel("Tempo [s]")
        ax.set_ylabel("Saída")
        ax.grid(True)
        ax.legend()
        self.canvas_control.draw()

    def atualizar_graficos_comparativos(self):
        if not self.resultados:
            return
        try:
            ident = self._identificacao_grafico_selecionada()
            setpoint = float(self.editSetpointGrafico.value())
            ordem_pade = int(self.comboPadeGrafico.currentText())
            metodos = ["CHR com 20% de sobresinal", "Cohen-Coon (CC)"]
            linhas = []

            self.fig_graficos.clear()
            ax = self.fig_graficos.add_subplot(111)
            tempo_final = max(ident.tempo_degrau + 8 * ident.tau + 4 * ident.theta, 100)
            t_ol, y_ol = resposta_malha_aberta_modelo(ident, amplitude_entrada=setpoint, tempo_final=tempo_final)
            metricas_ol = calcular_metricas(t_ol, y_ol, setpoint)
            ax.plot(t_ol, y_ol, "--", label=f"Malha aberta (erro={metricas_ol.erro_regime:.2f})", linewidth=1.1)

            for metodo in metodos:
                pid = obter_parametros(metodo, ident.k, ident.tau, ident.theta)
                estavel, polos = verificar_estabilidade(ident, pid, ordem_pade=ordem_pade)
                if estavel:
                    t_cl, y_cl, _ = resposta_malha_fechada(ident, pid, setpoint=setpoint, tempo_final=tempo_final, ordem_pade=ordem_pade)
                    metricas = calcular_metricas(t_cl, y_cl, setpoint)
                    ax.plot(t_cl, y_cl, label=f"{metodo} | Mp={metricas.overshoot:.1f}%", linewidth=1.4)
                else:
                    metricas = None
                linhas.append((metodo, pid, estavel, polos, metricas, metricas_ol))

            ax.axhline(setpoint, linestyle=":", label=f"SetPoint = {setpoint:.2f}")
            ax.set_title("Comparação dos métodos do Grupo 8")
            ax.set_xlabel("Tempo [s]")
            ax.set_ylabel("Saída")
            ax.grid(True)
            ax.legend()
            self.canvas_graficos.draw()
            self._preencher_tabela_comparacao(linhas)
            self._atualizar_resumo_comparacao(linhas)
        except Exception as exc:
            QMessageBox.critical(self, "Erro ao comparar métodos", str(exc))

    def _preencher_tabela_comparacao(self, linhas):
        self.tableComparacao.setRowCount(len(linhas))
        for row, (metodo, pid, estavel, polos, metricas, metricas_ol) in enumerate(linhas):
            valores = [
                metodo,
                f"{pid.Kp:.6f}",
                f"{pid.Ti:.6f}",
                f"{pid.Td:.6f}",
                "Sim" if estavel else "Não",
                "--" if metricas is None or not np.isfinite(metricas.tempo_subida) else f"{metricas.tempo_subida:.4f}",
                "--" if metricas is None or not np.isfinite(metricas.tempo_acomodacao) else f"{metricas.tempo_acomodacao:.4f}",
                "--" if metricas is None else f"{metricas.overshoot:.4f}",
                "--" if metricas is None else f"{metricas.erro_regime:.6f}",
                f"{metricas_ol.erro_regime:.6f}",
            ]
            for col, valor in enumerate(valores):
                self.tableComparacao.setItem(row, col, QTableWidgetItem(valor))
        self.tableComparacao.resizeColumnsToContents()

    def _atualizar_resumo_comparacao(self, linhas):
        textos = ["Análise automática dos métodos do Grupo 8:"]
        validas = []
        for metodo, pid, estavel, polos, metricas, metricas_ol in linhas:
            if not estavel or metricas is None:
                textos.append(f"- {metodo}: malha instável. Polos: {formatar_polos(polos)}")
                continue
            validas.append((metodo, metricas))
            ts_txt = "não acomodou" if not np.isfinite(metricas.tempo_acomodacao) else f"ts={metricas.tempo_acomodacao:.2f}s"
            textos.append(f"- {metodo}: tr={metricas.tempo_subida:.2f}s, {ts_txt}, Mp={metricas.overshoot:.2f}%, erro MF={metricas.erro_regime:.4f}.")
        if len(validas) >= 2:
            melhor_ts = min(validas, key=lambda x: np.inf if not np.isfinite(x[1].tempo_acomodacao) else x[1].tempo_acomodacao)
            menor_mp = min(validas, key=lambda x: x[1].overshoot)
            textos.append(f"Conclusão: menor tempo de acomodação em {melhor_ts[0]}; menor overshoot em {menor_mp[0]}.")
        self.textResumoGraficos.setPlainText("\n".join(textos))

    def exportar_figura(self, figura: Figure, nome_padrao: str):
        (BASE_DIR / "outputs").mkdir(exist_ok=True)
        caminho, _ = QFileDialog.getSaveFileName(
            self, "Exportar gráfico", str(BASE_DIR / "outputs" / nome_padrao), "Imagem PNG (*.png)"
        )
        if caminho:
            figura.savefig(caminho, dpi=160, bbox_inches="tight")
            QMessageBox.information(self, "Exportação concluída", f"Gráfico salvo em:\n{caminho}")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
