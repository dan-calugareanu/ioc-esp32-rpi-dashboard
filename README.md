# ESP32 → Raspberry Pi → navigateur : une chaîne IoT de bout en bout

Projet final de **UM4IN109 – Interface pour objets communicants** (IOC), Master Informatique,
Sorbonne Université campus Pierre et Marie Curie, année 2025-2026.

Le but du sujet : lire un capteur sur un ESP32, faire transiter la mesure par une Raspberry Pi 3,
et l'afficher dans un navigateur, avec un chemin retour pour allumer une LED depuis la page web.

Fait à deux : Dan Calugareanu et Abdulrahim Atteib.

```
 ESP32 (TTGO + OLED)                Raspberry Pi 3                       PC / téléphone
┌────────────────────┐   MQTT    ┌──────────────────────────┐   HTTP   ┌───────────────┐
│ photorésistance    │ ───────►  │ Mosquitto  :1883         │          │               │
│ LED, bouton, OLED  │           │ gateway.py  → JSON       │ ◄─────── │  navigateur   │
│                    │ ◄───────  │ server.py   :8000        │ ───────► │  (dashboard)  │
└────────────────────┘  commandes└──────────────────────────┘          └───────────────┘
        WiFi 2,4 GHz (hotspot iPhone)
```

## Ce qu'il y a dans le dépôt

```
esp32/ioc_esp32/      sketch Arduino (ioc_esp32.ino) + modèle de secrets.h
raspberry/            gateway.py, server.py, index.html : tout ce qui tourne sur la Rpi3
tools/                esp32_simulator.py : un faux ESP32 pour tester sans carte
docs/                 exemple du fichier JSON produit par la gateway
```

## Comment ça circule

| Topic MQTT              | Sens              | Contenu                                         |
|-------------------------|-------------------|-------------------------------------------------|
| `esp32/photoresistance` | ESP32 → Rpi       | valeur brute de l'ADC (0 à 4095), toutes les 2 s |
| `esp32/led`             | Rpi → ESP32       | `on` ou `off`                                   |
| `esp32/buzzer`          | Rpi → ESP32       | `on` ou `off` (voir « Limites »)                |
| `esp32/alerte`          | ESP32 → Rpi       | `URGENCE_SUR_SITE` quand on appuie sur le bouton |

Côté Raspberry, trois processus indépendants :

- **Mosquitto** reçoit tout et redistribue.
- **`gateway.py`** s'abonne à `esp32/photoresistance` et écrase `sensor_data.json` avec la dernière
  valeur et un timestamp. Pas d'historique, le sujet ne demandait que l'état courant.
- **`server.py`** sert la page, renvoie le JSON sur `/sensor`, et transforme `/led?etat=on|off`
  (et `/buzzer?...`) en messages MQTT.

La page interroge `/sensor` toutes les 2 secondes. En pratique on voit un changement de lumière
à l'écran 2 à 4 secondes après l'avoir provoqué.

## Matériel

- ESP32 de type TTGO avec écran OLED SSD1306 intégré (I²C : SDA = GPIO4, SCL = GPIO15)
- photorésistance sur GPIO36 (entrée ADC), LED intégrée sur GPIO2
- bouton « flash » de la carte (GPIO0) pour l'alerte
- Raspberry Pi 3 sous Raspberry Pi OS Bookworm
- un hotspot iPhone comme réseau commun, avec « Maximiser la compatibilité » activé : la Rpi3
  n'accroche que le 2,4 GHz et sans ça elle ne voit simplement pas le réseau

## Mise en route

### 1. Raspberry Pi

```bash
sudo apt install -y mosquitto mosquitto-clients python3-pip
pip3 install paho-mqtt --break-system-packages
```

Ajouter à la fin de `/etc/mosquitto/mosquitto.conf` pour accepter les connexions venant de l'ESP32
(réseau de TP uniquement, il n'y a aucune authentification) :

```
listener 1883
allow_anonymous true
```

puis `sudo systemctl restart mosquitto`. Copier le dossier `raspberry/` sur la Pi et lancer, dans
deux terminaux :

```bash
python3 gateway.py
python3 server.py
```

Le dashboard est alors sur `http://<ip-de-la-pi>:8000`.

### 2. ESP32

1. IDE Arduino 2.x, ajouter l'URL `https://dl.espressif.com/dl/package_esp32_index.json`
   dans les préférences, installer **esp32 by Espressif Systems 2.0.11**.
   La 1.0.6 conseillée en TP cherche `python` et pas `python3`, ce qui casse sur un macOS récent.
2. Bibliothèques : PubSubClient 2.8, Adafruit SSD1306 1.3.0, Adafruit GFX 1.10.14, Adafruit BusIO.
   La version de SSD1306 compte : les suivantes changent les constantes de couleur.
3. Dans `esp32/ioc_esp32/`, copier `secrets.h.example` en `secrets.h` et mettre le SSID, le mot de
   passe et l'IP de la Pi.
4. Téléverser. Si aucun port n'apparaît (`ls /dev/cu.*` sur Mac), changer de câble : on a perdu un
   moment avec un câble USB qui ne faisait que l'alimentation.

### 3. Sans carte : le simulateur

```bash
python3 tools/esp32_simulator.py
```

Il publie un compteur à la place de la photorésistance et affiche les commandes LED/buzzer qu'il
reçoit. On l'a utilisé pour valider toute la chaîne avant d'avoir l'ESP32 qui marchait. Adapter la
constante `BROKER` en haut du fichier à l'IP de votre Pi.

### Tester à la main

```bash
mosquitto_sub -h localhost -t "esp32/#" -v      # tout voir passer
mosquitto_pub -h localhost -t esp32/led -m on   # allumer la LED sans passer par le web
```

## Limites connues

- **Pas de buzzer.** La carte reçue n'en avait pas. Le code ESP32, la route `/buzzer` et les
  boutons de la page sont là, mais rien n'a pu être testé physiquement.
- **L'alerte n'est pas consommée côté Pi.** Le bouton publie bien sur `esp32/alerte` et l'OLED
  affiche « ALERTE ENVOYEE », mais la gateway n'est pas abonnée à ce topic : le message arrive au
  broker et s'arrête là. Un `mosquitto_sub` suffit à le voir.
- **Lecture/écriture du JSON non protégées.** Si `server.py` lit au moment où `gateway.py` écrit,
  on peut tomber sur un fichier à moitié écrit (le serveur renvoie alors « N/A »). Écrire dans un
  fichier temporaire puis `os.replace()` règlerait ça.
- **Le pourcentage de luminosité n'est pas calculé pareil partout** : l'OLED applique une échelle
  inversée entre 100 et 4000, la page affiche la valeur brute.
- **IP non fixe.** Sur le hotspot, la Pi change d'adresse selon l'ordre de connexion. Ordre qui a
  bien marché : iPhone, Rpi3, Mac, ESP32. Sinon, scan :
  `for i in {1..50}; do ping -c 1 -W 1 172.20.10.$i >/dev/null 2>&1 && echo "172.20.10.$i"; done`
- **Aucune sécurité** : broker anonyme, HTTP en clair, pas d'authentification sur les routes. C'est
  acceptable pour un TP sur un réseau jetable, pas au-delà.

## Pistes si on devait continuer

Historique des mesures (SQLite), abonnement de la gateway à `esp32/alerte`, MQTT avec
identifiants, IP fixe ou mDNS (`raspberrypi-CA.local`) pour ne plus scanner le réseau.

## Auteurs

- Dan Calugareanu
- Abdulrahim Atteib
