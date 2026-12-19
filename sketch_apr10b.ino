/*
Projet final IOC — Système IoT ESP32 ↔ Raspberry Pi 3 ↔ Navigateur Web
Étudiants :
- ATTEIB Abdulrahim — N° étudiant : 21201780 — Master SAR
- CALUGAREANU Dan — N° étudiant : 21522882 — Master SESI

Ce sketch est exécuté sur l’ESP32
Son rôle est de lire la photorésistance, contrôler les actionneurs disponibles
et échanger avec la Raspberry Pi via MQTT
*/

#include <WiFi.h>
#include <PubSubClient.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Wire.h>

// Identifiants du réseau WiFi utilisé pendant le projet
const char* ssid     = "VOTRE_SSID";
const char* password = "VOTRE_MOT_DE_PASSE";

// Adresse du broker MQTT, hébergé sur la Raspberry Pi
const char* mqtt_server = "172.20.10.2";
const int   mqtt_port   = 1883;

// Topics MQTT utilisés pour séparer les types de messages
const char* TOPIC_SENSOR = "esp32/photoresistance";
const char* TOPIC_LED    = "esp32/led";
const char* TOPIC_BUZZER = "esp32/buzzer";
const char* TOPIC_ALERTE = "esp32/alerte";

// Broches utilisées sur notre carte ESP32.
const int PIN_LUM       = 36;  // photoresistance
const int PIN_LED       = 2;   // LED intégrée
const int PIN_BUZZER    = 17;  // buzzer prévu dans le code, absent sur notre carte
const int PIN_BTN_FLASH = 0;   

// Variables utilisées pour afficher temporairement une alerte sur l’écran OLED
unsigned long alerteTimer = 0;
bool afficherAlerte = false;

// Configuration de l’écran OLED intégré
#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET 16
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// Objets nécessaires à la connexion WiFi et MQTT
WiFiClient   espClient;
PubSubClient client(espClient);

void callback(char* topic, byte* payload, unsigned int length) {
  // Cette fonction est appelée automatiquement quand l’ESP32 reçoit un message MQTT
  String msg = "";
  for (int i = 0; i < length; i++) msg += (char)payload[i];

  // Commande de la LED depuis le dashboard web.
  if (String(topic) == TOPIC_LED) {
    if (msg == "on")  digitalWrite(PIN_LED, HIGH);
    else              digitalWrite(PIN_LED, LOW);
  }

  // Commande du buzzer.
  // Le code est présent car la fonctionnalité était prévue, mais notre carte ne possédait pas physiquement ce composant
  if (String(topic) == TOPIC_BUZZER) {
    if (msg == "on")  ledcWriteTone(0, 1000);
    else              ledcWriteTone(0, 0);
  }
}

void setup_wifi() {
  // Connexion de l’ESP32 au réseau WiFi.
  Serial.print("Connexion WiFi à ");
  Serial.println(ssid);

  display.clearDisplay();
  display.setCursor(0, 0);
  display.println("Connexion WiFi...");
  display.println(ssid);
  display.display();

  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi connecté ! IP : ");
  Serial.println(WiFi.localIP());

  display.clearDisplay();
  display.setCursor(0, 0);
  display.println("WiFi connecte!");
  display.println(WiFi.localIP());
  display.display();
  delay(2000);
}

void reconnect_mqtt() {
  // Reconnexion automatique au broker si la connexion MQTT est perdue.
  while (!client.connected()) {
    Serial.print("Connexion MQTT...");

    display.clearDisplay();
    display.setCursor(0, 0);
    display.println("Connexion MQTT...");
    display.display();

    if (client.connect("ESP32Client")) {
      Serial.println("connecté !");
      client.subscribe(TOPIC_LED);
      client.subscribe(TOPIC_BUZZER);
    } else {
      Serial.print("Échec, rc=");
      Serial.print(client.state());
      Serial.println(" - nouvelle tentative dans 5s");
      delay(5000);
    }
  }
}

void update_oled(int lum) {
  // Conversion approximative de la valeur brute de luminosité en pourcentage
  int pct = map(lum, 100, 4000, 100, 0);
  if(pct < 0) pct = 0;
  if(pct > 100) pct = 100;

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(WHITE);

  display.setCursor(0, 0);
  display.println("=== IOC Dashboard ===");

  display.setCursor(0, 20);
  display.print("Luminosite : ");
  display.print(pct);
  display.println("%");

  display.setCursor(0, 35);
  display.print("Valeur brute: ");
  display.println(lum);

  display.setCursor(0, 50);
  if (afficherAlerte) {
    display.println("!!!ALERTE ENVOYEE!!!");
  } else {
    display.print("IP: ");
    display.println(WiFi.localIP());
  }

  display.display();
}

void setup() {
  Serial.begin(115200);

  // Initialisation de l’I2C pour l’écran OLED 
  Wire.begin(4, 15);
  if (!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED non trouvé !");
  }

  display.clearDisplay();
  display.setTextColor(WHITE);
  display.setCursor(0, 0);
  display.println("Demarrage...");
  display.display();

  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BTN_FLASH, INPUT_PULLUP);

  // Configuration PWM pour le buzzer prévu dans le code
  ledcSetup(0, 1000, 8);
  ledcAttachPin(PIN_BUZZER, 0);

  setup_wifi();

  // Configuration du client MQTT
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  // Maintien de la connexion MQTT
  if (!client.connected()) reconnect_mqtt();
  client.loop();

  // Si le bouton flash est appuyé, on publie une alerte MQTT
  if (digitalRead(PIN_BTN_FLASH) == LOW) {
    client.publish(TOPIC_ALERTE, "URGENCE_SUR_SITE");

    afficherAlerte = true;
    alerteTimer = millis();

    update_oled(analogRead(PIN_LUM));
    delay(300); 
  }

  // L’alerte reste affichée quelques secondes puis l’écran revient à l’état normal
  if (afficherAlerte && (millis() - alerteTimer > 3000)) {
    afficherAlerte = false;
    update_oled(analogRead(PIN_LUM));
  }

  // Toutes les 2 secondes, l’ESP32 lit la photorésistance publie la valeur par MQTT et met à jour l’écran OLED
  static unsigned long lastMsg = 0;
  if (millis() - lastMsg > 2000) {
    lastMsg = millis();
    int lum = analogRead(PIN_LUM);
    client.publish(TOPIC_SENSOR, String(lum).c_str());
    update_oled(lum);
  }
}
