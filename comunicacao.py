import pika
import json
import threading

class ClienteComunicacao:
    def __init__(self, on_message_callback, host='localhost'):
        self.on_message_callback = on_message_callback
        self.host = host
        self.connection = None
        self.channel = None
        self.thread = None
        self.running = False

    def buscar_topicos(self):
        import requests
        from requests.auth import HTTPBasicAuth
        try:
            response = requests.get(
                f"http://{self.host}:15672/api/queues",
                auth=HTTPBasicAuth('guest', 'guest'),
                timeout=3
            )
            if response.status_code == 200:
                queues = response.json()
                topicos = [q['name'] for q in queues if q['name'].startswith('sensor.')]
                return sorted(list(set(topicos)))
        except Exception as e:
            raise RuntimeError(f"Não foi possível conectar à API do Broker: {e}")
        return []

    def iniciar_consumo(self, topicos):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._consumir, args=(topicos,))
        self.thread.daemon = True
        self.thread.start()

    def _consumir(self, topicos):
        try:
            self.connection = pika.BlockingConnection(pika.ConnectionParameters(self.host))
            self.channel = self.connection.channel()
            self.channel.exchange_declare(exchange='iot_exchange', exchange_type='topic')

            result = self.channel.queue_declare(queue='', exclusive=True)
            queue_name = result.method.queue

            for topic in topicos:
                self.channel.queue_bind(exchange='iot_exchange', queue=queue_name, routing_key=topic)

            def callback(ch, method, properties, body):
                try:
                    dados = json.loads(body)
                    self.on_message_callback(method.routing_key, dados)
                except Exception:
                    pass

            self.channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
            self.channel.start_consuming()
        except Exception as e:
            self.on_message_callback("erro", {"sensor_id": "Sistema", "valor": f"Erro de conexão: {e}"})
        finally:
            self.running = False

    def parar(self):
        self.running = False
        if self.connection and self.connection.is_open:
            try:
                self.connection.close()
            except Exception:
                pass


class SensorComunicacao:
    def __init__(self, host='localhost'):
        self.host = host
        self.connection = None
        self.channel = None

    def conectar(self):
        if not self.connection or self.connection.is_closed:
            self.connection = pika.BlockingConnection(pika.ConnectionParameters(self.host))
            self.channel = self.connection.channel()
            self.channel.exchange_declare(exchange='iot_exchange', exchange_type='topic')

    def declarar_topico(self, tipo, sensor_id):
        self.conectar()
        topic = f"sensor.{tipo}.{sensor_id}"
        self.channel.queue_declare(queue=topic, durable=True)
        self.channel.queue_bind(exchange='iot_exchange', queue=topic, routing_key=topic)
        return topic

    def enviar_alerta(self, topic, mensagem):
        self.conectar()
        self.channel.basic_publish(
            exchange='iot_exchange',
            routing_key=topic,
            body=json.dumps(mensagem)
        )

    def desconectar(self):
        if self.connection and self.connection.is_open:
            try:
                self.connection.close()
            except Exception:
                pass
