import json
import random
import time
import uuid
import os 
import paho.mqtt.client as mqtt


BROKER = os.getenv("MQTT_BROKER", "localhost") #conexão com qualquer rede 
PORT = 1883

TOPICO_SINAIS = "hospital/paciente1/sinais"
TOPICO_STATUS = "hospital/paciente1/status"

CLIENT_ID = f"paciente1-{uuid.uuid4().hex[:8]}"


def gerar_sinais_vitais():
    # Escolha a situação: normal, atencao ou crise
    situacao = "atencao"

    if situacao == "normal":
        batimentos = random.randint(60, 100)
        oxigenacao = random.randint(95, 100)

    elif situacao == "atencao":
        batimentos = random.randint(101, 110)
        oxigenacao = random.randint(93, 94)

    elif situacao == "crise":
        batimentos = random.randint(120, 150)
        oxigenacao = random.randint(85, 89)

    return {
        "paciente": 1,
        "batimentos": batimentos,
        "oxigenacao": oxigenacao,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }


cliente = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=CLIENT_ID,
    protocol=mqtt.MQTTv311
)

# Last Will: executado pelo broker se houver
# desconexão inesperada do paciente.
cliente.will_set(
    TOPICO_STATUS,
    payload='{"paciente":1,"status":"offline"}',
    qos=1,
    retain=True
)


def ao_conectar(cliente, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Paciente 1 conectado ao broker MQTT!")

        cliente.publish(
            TOPICO_STATUS,
            '{"paciente":1,"status":"online"}',
            qos=1,
            retain=True
        )
    else:
        print(f"Falha na conexão: {reason_code}")


cliente.on_connect = ao_conectar


try:
    print("Conectando ao Mosquitto...")

    cliente.connect(BROKER, PORT, keepalive=10)
    cliente.loop_start()

    while not cliente.is_connected():
        time.sleep(5.0)

    print("Iniciando envio dos sinais vitais...\n")

    while True:
        dados = gerar_sinais_vitais()

        mensagem = json.dumps(dados)

        cliente.publish(
            TOPICO_SINAIS,
            mensagem,
            qos=1
        )

        print(f"Enviado: {mensagem}")

        time.sleep(2)

except KeyboardInterrupt:
    print("\nEncerrando simulador...")

    cliente.publish(
        TOPICO_STATUS,
        '{"paciente":1,"status":"offline"}',
        qos=1,
        retain=True
    ).wait_for_publish()

    cliente.disconnect()
    cliente.loop_stop()

except Exception as erro:
    print(f"Erro: {erro}")

    cliente.disconnect()
    cliente.loop_stop()
