import tkinter as tk
from tkinter import scrolledtext
import queue
from comunicacao import ClienteComunicacao

class ClienteApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Painel do Cliente IoT")
        self.root.geometry("450x550")
        
        self.fila_mensagens = queue.Queue()
        self.conectado = False
        self.comunicacao = ClienteComunicacao(self.processar_mensagem)
        
        self.criar_interface()
        # Inicia o loop para verificar novas mensagens na fila e jogar na tela
        self.verificar_fila()

    def criar_interface(self):
        # IP do Broker
        frame_host = tk.Frame(self.root)
        frame_host.pack(pady=5, fill=tk.X, padx=20)
        
        tk.Label(frame_host, text="IP do Broker:", font=('Arial', 10, 'bold')).pack(side=tk.LEFT, padx=5)
        self.entry_host = tk.Entry(frame_host, font=('Arial', 10))
        self.entry_host.insert(0, "localhost")
        self.entry_host.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

        # Título da seleção
        tk.Label(self.root, text="Tópicos Disponíveis no Broker:", font=('Arial', 12, 'bold')).pack(pady=5)

        # Container para a Listbox com Scrollbar
        frame_listbox = tk.Frame(self.root)
        frame_listbox.pack(pady=5, fill=tk.BOTH, expand=True, padx=20)

        scrollbar = tk.Scrollbar(frame_listbox)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Listbox com múltipla seleção (exportselection=False previne perda de foco/seleção)
        self.listbox_topicos = tk.Listbox(
            frame_listbox, 
            selectmode=tk.MULTIPLE, 
            exportselection=False, 
            yscrollcommand=scrollbar.set, 
            height=6, 
            font=('Arial', 10)
        )
        self.listbox_topicos.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.listbox_topicos.yview)

        # Container de botões de controle
        frame_botoes = tk.Frame(self.root)
        frame_botoes.pack(pady=10)

        self.btn_buscar = tk.Button(frame_botoes, text="Buscar Tópicos", command=self.buscar_topicos_no_broker, bg="lightblue", font=('Arial', 10, 'bold'))
        self.btn_buscar.grid(row=0, column=0, padx=10)

        self.btn_assinar = tk.Button(frame_botoes, text="Conectar e Assinar", command=self.iniciar_assinatura, bg="lightgreen", font=('Arial', 10, 'bold'))
        self.btn_assinar.grid(row=0, column=1, padx=10)

        # Área de exibição de mensagens
        tk.Label(self.root, text="Mensagens Recebidas em Tempo Real:", font=('Arial', 11, 'bold')).pack(pady=5)
        self.text_area = scrolledtext.ScrolledText(self.root, width=50, height=12)
        self.text_area.pack(pady=5, padx=20, fill=tk.BOTH, expand=True)

    def buscar_topicos_no_broker(self):
        try:
            ip_broker = self.entry_host.get().strip()
            if not ip_broker:
                ip_broker = 'localhost'
            self.comunicacao.host = ip_broker
            
            topicos = self.comunicacao.buscar_topicos()
            self.listbox_topicos.delete(0, tk.END)
            
            if not topicos:
                self.listbox_topicos.insert(tk.END, "(Nenhum tópico encontrado - ative um sensor)")
                return

            for topico in topicos:
                self.listbox_topicos.insert(tk.END, topico)
                
            self.fila_mensagens.put("Lista de tópicos atualizada com sucesso.\n")
        except Exception as e:
            self.listbox_topicos.delete(0, tk.END)
            self.listbox_topicos.insert(tk.END, "(Erro ao conectar com o Broker)")
            self.fila_mensagens.put(f"[Erro] {e}\n")

    def iniciar_assinatura(self):
        selected_indices = self.listbox_topicos.curselection()
        
        # Validar se há tópicos selecionados
        topicos = []
        for i in selected_indices:
            val = self.listbox_topicos.get(i)
            if not val.startswith("("):  # Evita selecionar os placeholders de erro ou vazio
                topicos.append(val)

        if not topicos:
            self.fila_mensagens.put("Selecione pelo menos um tópico válido na lista!\n")
            return

        ip_broker = self.entry_host.get().strip()
        if not ip_broker:
            ip_broker = 'localhost'
            
        # Se mudou o IP, para o consumo anterior e altera o host
        if self.comunicacao.host != ip_broker:
            self.comunicacao.parar()
            self.comunicacao.host = ip_broker

        # Alterna o botão para permitir desconexão
        self.btn_assinar.config(text="Desconectar", command=self.desconectar_assinatura, bg="lightcoral")
        self.btn_buscar.config(state=tk.DISABLED)
        self.listbox_topicos.config(state=tk.DISABLED)
        self.entry_host.config(state=tk.DISABLED)
        
        self.fila_mensagens.put(f"Assinando: {', '.join(topicos)}...\n")

        self.conectado = True
        self.comunicacao.iniciar_consumo(topicos)

    def desconectar_assinatura(self):
        self.comunicacao.parar()
        self.conectado = False
        
        # Restaura os botões e estado da interface
        self.btn_assinar.config(text="Conectar e Assinar", command=self.iniciar_assinatura, bg="lightgreen")
        self.btn_buscar.config(state=tk.NORMAL)
        self.listbox_topicos.config(state=tk.NORMAL)
        self.entry_host.config(state=tk.NORMAL)
        
        self.fila_mensagens.put("Desconectado. Escolha novos tópicos e assine novamente.\n")

    def processar_mensagem(self, routing_key, dados):
        if routing_key == "erro":
            msg_formatada = f"[Erro] {dados['valor']}\n"
        else:
            msg_formatada = f"[{routing_key}] Sensor: {dados['sensor_id']} | Valor: {dados['valor']}\n"
        self.fila_mensagens.put(msg_formatada)

    def verificar_fila(self):
        # Verifica se há mensagens do RabbitMQ a cada 100ms e joga no Text Area
        while not self.fila_mensagens.empty():
            msg = self.fila_mensagens.get()
            self.text_area.insert(tk.END, msg)
            self.text_area.see(tk.END)
        
        self.root.after(100, self.verificar_fila)

    def on_closing(self):
        self.comunicacao.parar()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ClienteApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()