import json
import os
import random
import threading
import time
import uuid

import paho.mqtt.client as mqtt


BROKER = os.getenv("MQTT_BROKER", "localhost")  # conexão com qualquer rede
PORT = 1883

TOPICO_SINAIS = "hospital/paciente2/sinais"
TOPICO_STATUS = "hospital/paciente2/status"
TOPICO_COMANDOS = "hospital/paciente2/comandos"  # comandos para os atuadores

CLIENT_ID = f"paciente2-{uuid.uuid4().hex[:8]}"

# Situação atual do paciente: normal, atencao ou crise.
# É alterada pelo teclado enquanto o programa roda.
situacao = "normal"


def gerar_sinais_vitais():
    if situacao == "normal":
        batimentos = random.randint(60, 100)
        oxigenacao = random.randint(95, 100)

    elif situacao == "atencao":
        batimentos = random.randint(101, 110)
        oxigenacao = random.randint(93, 94)

    else:  # crise
        batimentos = random.randint(120, 150)
        oxigenacao = random.randint(85, 89)

    return {
        "paciente": 2,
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
    payload='{"paciente":2,"status":"offline"}',
    qos=1,
    retain=True
)


def ao_conectar(cliente, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("Paciente 2 conectado ao broker MQTT!")

        cliente.publish(
            TOPICO_STATUS,
            '{"paciente":2,"status":"online"}',
            qos=1,
            retain=True
        )

        # Escuta os comandos enviados aos atuadores deste paciente
        cliente.subscribe(TOPICO_COMANDOS, qos=1)
    else:
        print(f"Falha na conexão: {reason_code}")


def ao_receber(cliente, userdata, mensagem):
    """Simula os atuadores: mostra o comando recebido."""
    try:
        comando = json.loads(mensagem.payload.decode())
    except (ValueError, UnicodeDecodeError):
        print(f"\n[ATUADOR] Comando inválido recebido: {mensagem.payload}")
        return

    print("\n--- COMANDO RECEBIDO ---")
    print(f"Atuador: {comando.get('atuador', 'desconhecido')}")
    print(f"Ação: {comando.get('acao', 'desconhecida')}")
    print(f"Origem: {comando.get('origem', 'não informada')}\n")


def ler_teclado():
    """Roda em paralelo: muda a situação do paciente pelo teclado."""
    global situacao

    opcoes = {"n": "normal", "a": "atencao", "c": "crise"}

    print("Comandos: [n] normal | [a] atenção | [c] CRISE | [q] sair")

    while True:
        try:
            tecla = input().strip().lower()
        except EOFError:
            return

        if tecla in opcoes:
            situacao = opcoes[tecla]
            print(f">>> Situação alterada para: {situacao.upper()}")
        elif tecla == "q":
            raise_keyboard_interrupt()
        elif tecla:
            print("Use n, a, c ou q.")


def raise_keyboard_interrupt():
    # Encerra o programa principal como se fosse Ctrl+C
    import _thread
    _thread.interrupt_main()


try:
    print("Conectando ao Mosquitto...")

    cliente.on_connect = ao_conectar
    cliente.on_message = ao_receber

    cliente.connect(BROKER, PORT, keepalive=10)
    cliente.loop_start()

    while not cliente.is_connected():
        time.sleep(0.1)

    threading.Thread(target=ler_teclado, daemon=True).start()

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
        '{"paciente":2,"status":"offline"}',
        qos=1,
        retain=True
    ).wait_for_publish()

    cliente.disconnect()
    cliente.loop_stop()

except Exception as erro:
    print(f"Erro: {erro}")

    cliente.disconnect()
    cliente.loop_stop()
