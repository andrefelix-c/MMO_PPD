import tkinter as tk
from tkinter import messagebox
import random
from comunicacao import SensorComunicacao

class SensorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sensor IoT")
        self.root.geometry("350x400")
        
        # Conexão RabbitMQ
        self.comunicacao = SensorComunicacao()
        self.comunicacao.conectar()
        
        self.simulando = False

        self.criar_interface()

    def criar_interface(self):
        # ID do Sensor
        tk.Label(self.root, text="ID do Sensor:").pack(pady=5)
        self.entry_id = tk.Entry(self.root)
        self.entry_id.pack()

        # Tipo do Sensor
        tk.Label(self.root, text="Parâmetro Monitorado:").pack(pady=5)
        self.var_tipo = tk.StringVar(value="temperatura")
        opcoes = ["temperatura", "umidade", "velocidade"]
        tk.OptionMenu(self.root, self.var_tipo, *opcoes).pack()

        # Limites
        frame_limites = tk.Frame(self.root)
        frame_limites.pack(pady=10)
        
        tk.Label(frame_limites, text="Mínimo:").grid(row=0, column=0)
        self.entry_min = tk.Entry(frame_limites, width=10)
        self.entry_min.grid(row=0, column=1, padx=5)

        tk.Label(frame_limites, text="Máximo:").grid(row=0, column=2)
        self.entry_max = tk.Entry(frame_limites, width=10)
        self.entry_max.grid(row=0, column=3, padx=5)

        # Leitura Atual
        tk.Label(self.root, text="Nova Leitura:").pack(pady=10)
        self.entry_leitura = tk.Entry(self.root, font=('Arial', 14))
        self.entry_leitura.pack()

        # Botão Enviar e Simular
        frame_acoes = tk.Frame(self.root)
        frame_acoes.pack(pady=15)
        
        tk.Button(frame_acoes, text="Atualizar Leitura", command=self.verificar_e_enviar, bg="lightblue").grid(row=0, column=0, padx=5)
        
        self.btn_simular = tk.Button(frame_acoes, text="Simular (2s)", command=self.alternar_simulacao, bg="lightyellow")
        self.btn_simular.grid(row=0, column=1, padx=5)

        # Log
        self.log = tk.Text(self.root, height=5, width=40)
        self.log.pack(pady=5)

    def verificar_e_enviar(self):
        try:
            sensor_id = self.entry_id.get().strip()
            tipo = self.var_tipo.get()
            vmin = float(self.entry_min.get())
            vmax = float(self.entry_max.get())
            leitura = float(self.entry_leitura.get())

            if not sensor_id:
                messagebox.showerror("Erro", "Por favor, defina um ID para o sensor.")
                return

            if vmin >= vmax:
                messagebox.showerror("Erro", "O limite Mínimo deve ser estritamente menor que o limite Máximo.")
                return

            # Declara e registra o tópico dinâmico deste sensor específico no Broker
            topic = self.comunicacao.declarar_topico(tipo, sensor_id)

            if leitura <= vmin or leitura >= vmax:
                mensagem = {
                    "sensor_id": sensor_id,
                    "parametro": tipo,
                    "valor": leitura,
                    "alerta": "LIMITE ATINGIDO"
                }
                
                self.comunicacao.enviar_alerta(topic, mensagem)
                self.atualizar_log(f"ALERTA ENVIADO: {leitura} ({tipo}) no tópico {topic}")
            else:
                self.atualizar_log(f"Leitura Normal: {leitura}. Nenhuma ação.")

        except ValueError:
            messagebox.showerror("Erro", "Por favor, insira apenas números nos campos de limites e leitura.")

    def alternar_simulacao(self):
        if self.simulando:
            self.simulando = False
            self.btn_simular.config(text="Simular (2s)", bg="lightyellow")
            self.atualizar_log("Simulação de envio automático parada.")
        else:
            try:
                # Validar se o ID e limites foram definidos antes de simular
                self.entry_id.get().strip()
                vmin = float(self.entry_min.get())
                vmax = float(self.entry_max.get())
                
                if vmin >= vmax:
                    messagebox.showerror("Erro", "O limite Mínimo deve ser estritamente menor que o limite Máximo.")
                    return
            except ValueError:
                messagebox.showerror("Erro", "Configure valores numéricos para limites Mínimo/Máximo e ID do Sensor antes de simular.")
                return
            
            self.simulando = True
            self.btn_simular.config(text="Parar Simulação", bg="lightcoral")
            self.atualizar_log("Simulação de envio automático iniciada.")
            self.executar_simulacao()

    def executar_simulacao(self):
        if not self.simulando:
            return

        try:
            sensor_id = self.entry_id.get().strip()
            tipo = self.var_tipo.get()
            vmin = float(self.entry_min.get())
            vmax = float(self.entry_max.get())

            if not sensor_id:
                self.atualizar_log("Erro: Defina um ID para o sensor. Parando simulação...")
                self.alternar_simulacao()
                return

            # Gera um valor randômico com base nos limites para simular oscilações e gerar alertas interessantes
            faixa = vmax - vmin
            leitura = round(random.uniform(vmin - 0.2 * faixa, vmax + 0.2 * faixa), 2)
            
            # Insere no campo de leitura atual
            self.entry_leitura.delete(0, tk.END)
            self.entry_leitura.insert(0, str(leitura))

            # Declara e registra o tópico dinâmico deste sensor específico no Broker
            topic = self.comunicacao.declarar_topico(tipo, sensor_id)

            if leitura <= vmin or leitura >= vmax:
                mensagem = {
                    "sensor_id": sensor_id,
                    "parametro": tipo,
                    "valor": leitura,
                    "alerta": "LIMITE ATINGIDO"
                }
                
                self.comunicacao.enviar_alerta(topic, mensagem)
                self.atualizar_log(f"ALERTA ENVIADO: {leitura} ({tipo}) no tópico {topic}")
            else:
                self.atualizar_log(f"Leitura Normal: {leitura}. Nenhuma ação.")
                
        except ValueError:
            self.atualizar_log("Erro nos valores de limite. Parando simulação...")
            self.alternar_simulacao()
            return

        # Agenda o próximo ciclo de simulação em 2 segundos (2000ms)
        self.root.after(2000, self.executar_simulacao)

    def atualizar_log(self, texto):
        self.log.insert(tk.END, texto + "\n")
        self.log.see(tk.END)

    def on_closing(self):
        self.comunicacao.desconectar()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SensorApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()