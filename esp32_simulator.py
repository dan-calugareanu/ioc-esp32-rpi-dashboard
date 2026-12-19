"""
Projet final IOC — Système IoT ESP32 ↔ Raspberry Pi 3 ↔ Navigateur Web
Étudiants :
- ATTEIB Abdulrahim — N° étudiant : 21201780 — Master SAR
- CALUGAREANU Dan — N° étudiant : 21522882 — Master SESI

Ce fichier a été commenté pour expliquer le rôle du programme dans l’architecture globale du projet
"""

import paho.mqtt.client as mqtt
import time

# Ce simulateur a été utilisé pendant la preuve de concept
# L’objectif était de tester toute la chaîne MQTT + Gateway + serveur web avant d’avoir l’ESP32 réel fonctionnel
# Il joue donc le rôle d’un faux ESP32 : il publie des valeurs de capteur et reçoit les commandes envoyées depuis le dashboard web

BROKER = "172.20.10.2"  # Adresse IP de la Raspberry Pi 3 qui héberge Mosquitto
TOPIC_SENSOR  = "esp32/photoresistance"
TOPIC_LED     = "esp32/led"
TOPIC_BUZZER  = "esp32/buzzer"

# Création du client MQTT.
# Tous les échanges avec le broker passent par cet objet
client = mqtt.Client()

def on_message(client, userdata, msg):
    """Fonction appelée automatiquement quand une commande MQTT est reçue."""
    topic = msg.topic
    valeur = msg.payload.decode()

    # Dans le vrai ESP32, ces commandes modifient l’état des actionneurs
    # Ici, on les affiche seulement pour vérifier que la communication fonctionne
    if topic == TOPIC_LED:
        print(f"[ESP32] Commande LED reçue : {valeur}")
    elif topic == TOPIC_BUZZER:
        print(f"[ESP32] Commande BUZZER reçue : {valeur}")


client.on_message = on_message

# Connexion au broker MQTT puis abonnement aux topics de commande
client.connect(BROKER)
client.subscribe(TOPIC_LED)
client.subscribe(TOPIC_BUZZER)

# La boucle réseau MQTT est lancée en arrière-plan afin de recevoir les commandes
client.loop_start()

# Publication périodique d’une valeur simulée
# Dans l’ESP32, cette valeur correspond à la lecture de la photorésistance
counter = 0
while True:
    client.publish(TOPIC_SENSOR, counter)
    print(f"[ESP32] Publié valeur capteur : {counter}")
    counter += 1
    time.sleep(2)
