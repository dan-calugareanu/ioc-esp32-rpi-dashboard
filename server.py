"""
Projet final IOC — Système IoT ESP32 ↔ Raspberry Pi 3 ↔ Navigateur Web
Étudiants :
- ATTEIB Abdulrahim — N° étudiant : 21201780 — Master SAR
- CALUGAREANU Dan — N° étudiant : 21522882 — Master SESI

Ce fichier a été commenté pour expliquer le rôle du programme dans l’architecture globale du projet
"""

import json
import paho.mqtt.client as mqtt
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Ce serveur HTTP est exécuté sur la Raspberry Pi
# Il sert la page web du dashboard et permet aussi d’envoyer des commandes à l’ESP32
# Il fait donc le lien entre le navigateur web et le broker MQTT

BROKER = "localhost"  # Broker Mosquitto lancé sur la Raspberry Pi
TOPIC_LED = "esp32/led"
TOPIC_BUZZER = "esp32/buzzer"
DB_FILE = "sensor_data.json"

# Client MQTT utilisé par le serveur pour publier des commandes vers l’ESP32.
mqtt_client = mqtt.Client()
mqtt_client.connect(BROKER)
mqtt_client.loop_start()

class Handler(BaseHTTPRequestHandler):

    # On désactive les logs automatiques pour garder le terminal lisible
    def log_message(self, format, *args):
        pass

    def do_GET(self):
        """Traite les requêtes HTTP envoyées par le navigateur."""
        parsed = urlparse(self.path)

        # Route principale : envoie la page HTML du dashboard
        if parsed.path == "/" or parsed.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())

        # Route /sensor : renvoie au navigateur la dernière valeur reçue du capteur
        elif parsed.path == "/sensor":
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            try:
                with open(DB_FILE, "r") as f:
                    data = f.read()
            except:
                # Valeur de secours si la Gateway n’a pas encore écrit le fichier
                data = '{"valeur": "N/A", "timestamp": 0}'
            self.wfile.write(data.encode())

        # Route /led?etat=on|off : publie une commande MQTT vers l’ESP32
        elif parsed.path == "/led":
            params = parse_qs(parsed.query)
            etat = params.get("etat", ["off"])[0]
            mqtt_client.publish(TOPIC_LED, etat)
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "led": etat}).encode())

        # Route /buzzer?etat=on|off : conservée car le code buzzer avait été prévu.
        # Notre carte ne possédait pas physiquement de buzzer, mais la logique MQTT est prête
        elif parsed.path == "/buzzer":
            params = parse_qs(parsed.query)
            etat = params.get("etat", ["off"])[0]
            mqtt_client.publish(TOPIC_BUZZER, etat)
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "buzzer": etat}).encode())

        else:
            self.send_response(404)
            self.end_headers()

print("[Serveur] Démarrage sur http://localhost:8000")

# Le serveur écoute sur toutes les interfaces réseau de la Raspberry Pi, port 8000
httpd = HTTPServer(("", 8000), Handler)
httpd.serve_forever()
