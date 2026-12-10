
import json
import os
import paho.mqtt.client as mqtt

# IP do computador onde está rodando o Mosquitto
BROKER = os.getenv("MQTT_BROKER", "IP_DO_PC1")
PORT = 1883

TOPICO_SINAIS = "hospital/paciente1/sinais"
TOPICO_STATUS = "hospital/paciente1/status"


def ao_conectar(cliente, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Monitoramento conectado ao broker MQTT!")

        cliente.subscribe(TOPICO_SINAIS)
        cliente.subscribe(TOPICO_STATUS)

        print("Aguardando dados do paciente...\n")
    else:
        print(f"Falha na conexão: {reason_code}")


def ao_receber(cliente, userdata, mensagem):
    dados = json.loads(mensagem.payload.decode())

    if mensagem.topic == TOPICO_SINAIS:
        print("\n--- SINAIS VITAIS ---")
        print(f"Paciente: {dados['paciente']}")
        print(f"Batimentos: {dados['batimentos']} bpm")
        print(f"Oxigenação: {dados['oxigenacao']}%")
        print(f"Horário: {dados['timestamp']}")

    elif mensagem.topic == TOPICO_STATUS:
        print("\n--- STATUS DO PACIENTE ---")
        print(f"Paciente: {dados['paciente']}")
        print(f"Status: {dados['status'].upper()}")


cliente = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    protocol=mqtt.MQTTv311
)

cliente.on_connect = ao_conectar
cliente.on_message = ao_receber

try:
    print("Conectando ao broker...")

    cliente.connect(BROKER, PORT, keepalive=60)
    cliente.loop_forever()

except KeyboardInterrupt:
    print("\nMonitoramento encerrado.")

except Exception as erro:
    print(f"Erro na conexão: {erro}")
