# Simulação de Ambiente IoT com Middleware Orientado a Mensagens (MOM)

Este projeto simula um ambiente de **Internet das Coisas (IoT)** utilizando uma arquitetura baseada em troca de mensagens com o intermediário **RabbitMQ** (Message-Oriented Middleware — MOM). A comunicação segue o modelo **Publish/Subscribe (Pub/Sub)**, garantindo total desacoplamento entre os sensores e os clientes de monitoramento.

O projeto foi desenvolvido para a disciplina de **Programação Paralela e Distribuída** do curso de Engenharia de Computação (IFCE).

---

## 🏗️ Arquitetura do Sistema

A comunicação é estruturada da seguinte forma:

```
[Sensor 01 (Temperatura)]  ── publica ──▶  [Broker (RabbitMQ)]  ── entrega ──▶  [Cliente A]
[Sensor 02 (Umidade)]      ── publica ──▶     (iot_exchange)    ── entrega ──▶  [Cliente B]
[Sensor 03 (Temperatura)]  ── publica ──▶                       ── entrega ──▶  [Cliente A]
```

* **Sensores ([sensor_ui.py](sensor_ui.py))**: Cada sensor monitora um parâmetro específico (`temperatura`, `umidade` ou `velocidade`), tem um ID único e publica mensagens automaticamente quando atinge ou extrapola limites de máximo/mínimo definidos (inclusivo). Conta também com modo de simulação automática.
* **Broker (RabbitMQ)**: Responsável por receber as mensagens enviadas pelos sensores e distribuí-las aos clientes que assinaram os respectivos tópicos de interesse.
* **Clientes ([cliente_ui.py](cliente_ui.py))**: Consultam dinamicamente a API de Gerenciamento do Broker para descobrir quais sensores/tópicos estão disponíveis e permitem a assinatura múltipla em tempo real para exibir os alertas gerados.
* **Módulo de Comunicação ([comunicacao.py](comunicacao.py))**: Encapsula toda a lógica de rede (RabbitMQ/Pika e requests HTTP) de forma desacoplada da interface gráfica Tkinter.

---

## 🛠️ Requisitos e Configuração

### 1. Pré-requisitos

* **Python 3.12+** instalado.
* **Docker** instalado e rodando.

### 2. Rodando o Broker (RabbitMQ) com Docker

Inicie o container oficial do RabbitMQ com o plugin de gerenciamento habilitado. Para permitir conexões de outras máquinas da rede local usando as credenciais padrão (`guest`/`guest`), inclua a variável de ambiente para liberar o acesso de loopback:

```bash
docker run -d --name rabbitmq -e RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS="-rabbit loopback_users none" -p 5672:5672 -p 15672:15672 rabbitmq:3-management
```

Você pode acessar o painel administrativo do RabbitMQ no navegador através do endereço `http://localhost:15672` (ou o IP da máquina do Broker na rede) usando o usuário `guest` e a senha `guest`.

### 3. Instalação das Dependências

Instale os pacotes requeridos listados no `requirements.txt`:

```bash
pip install -r requirements.txt
```

---

## 🚀 Como Executar as Aplicações

Você pode instanciar quantos sensores e clientes desejar de forma concorrente.

### Passo 1: Iniciar Sensores

Abra um terminal para cada sensor que deseja criar e execute:

```bash
python sensor_ui.py
```

Na interface de cada sensor:

1. Digite um **ID do Sensor** único (ex: `S-Temp-01`, `S-Umid-02`).
2. Selecione o **Parâmetro Monitorado** (`temperatura`, `umidade` ou `velocidade`).
3. Configure os **Limites Mínimo e Máximo**.
4. **Enviar alertas**:
   * *Manual*: Insira um valor em **Nova Leitura** e clique em **Atualizar Leitura** (o alerta será enviado caso o valor seja menor/igual ao mínimo ou maior/igual ao máximo).
   * *Automático (Simulação)*: Clique em **Simular (2s)**. O sensor passará a gerar e enviar dados randômicos a cada 2 segundos, testando os limites e registrando o tópico automaticamente no Broker.

### Passo 2: Iniciar o Cliente de Monitoramento

Abra um novo terminal e execute:

```bash
python cliente_ui.py
```

Na interface do cliente:

1. Clique em **Buscar Tópicos**. O cliente se comunicará com o RabbitMQ e listará todas as filas ativas registradas pelos sensores (no formato `sensor.<tipo>.<sensor_id>`).
2. **Selecione os tópicos** desejados clicando sobre eles no painel (é possível selecionar múltiplos tópicos ao mesmo tempo).
3. Clique em **Conectar e Assinar** para começar a receber as mensagens em tempo real na área de log.
4. Para alterar as assinaturas, basta clicar em **Desconectar**, reajustar a seleção de tópicos e assinar novamente.

---

## 📁 Estrutura de Arquivos

* [comunicacao.py](comunicacao.py): Contém as classes `ClienteComunicacao` e `SensorComunicacao`.
* [sensor_ui.py](sensor_ui.py): Interface gráfica Tkinter para controle e simulação dos sensores.
* [cliente_ui.py](cliente_ui.py): Interface gráfica Tkinter para busca e monitoramento dinâmico de múltiplos tópicos.
* [requirements.txt](requirements.txt): Declaração das dependências do Python (`pika` e `requests`).

---

## 📦 Executáveis Gerados

Para facilitar a execução sem precisar de um interpretador Python e dependências instaladas na máquina, foram gerados arquivos executáveis standalone (.exe) para Windows:

* **Cliente**: Localizado no diretório [dist/cliente_ui.exe](file:///c:/Users/EBMQUINTTO/Desktop/IF/PPD/MMO/dist/cliente_ui.exe)
* **Sensor**: Localizado no diretório [dist/sensor_ui.exe](file:///c:/Users/EBMQUINTTO/Desktop/IF/PPD/MMO/dist/sensor_ui.exe)

Para utilizá-los, certifique-se apenas de que o Broker (RabbitMQ) está rodando localmente no Docker e execute os arquivos diretamente.
