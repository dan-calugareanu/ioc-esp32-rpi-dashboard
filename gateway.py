"""
Projet final IOC — Système IoT ESP32 ↔ Raspberry Pi 3 ↔ Navigateur Web
Étudiants :
- ATTEIB Abdulrahim — N° étudiant : 21201780 — Master SAR
- CALUGAREANU Dan — N° étudiant : 21522882 — Master SESI

Ce fichier a été commenté pour expliquer le rôle du programme dans l’architecture globale du projet.
"""

import paho.mqtt.client as mqtt
import json, time

# La Gateway est le lien entre le monde MQTT et le stockage utilisé par le serveur web
# Elle reste active en permanence sur la Raspberry Pi
# Son rôle est de recevoir les mesures publiées par l’ESP32 et de conserver la dernière valeur.

BROKER = "localhost" 
TOPIC_SENSOR = "esp32/photoresistance"
DB_FILE = "sensor_data.json"

def on_message(client, userdata, msg):
    """Fonction appelée à chaque nouvelle mesure reçue depuis l’ESP32."""
    value = msg.payload.decode()
    print(f"[Gateway] Reçu : {value}")

    # On stocke uniquement la dernière valeur du capteur.
    # Ce choix est suffisant pour notre dashboard, qui affiche l’état courant du système.
    with open(DB_FILE, "w") as f:
        json.dump({"valeur": value, "timestamp": time.time()}, f)

client = mqtt.Client()
client.on_message = on_message


client.connect(BROKER)
client.subscribe(TOPIC_SENSOR)

print("[Gateway] En écoute...")

#la Gateway reste en attente permanente des messages MQTT.
client.loop_forever()
