#define LED_PIN 2  // Built-in blue LED on classic ESP32-WROOM boards

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(115200);
}

void loop() {
  if (Serial.available()) {
    String cmd = Serial.readStringUntil('\n');
    cmd.trim();  // Remove \r or extra spaces

    if (cmd == "ON") {
      digitalWrite(LED_PIN, HIGH);
      Serial.println("LED is ON");
    } else if (cmd == "OFF") {
      digitalWrite(LED_PIN, LOW);
      Serial.println("LED is OFF");
    }
  }
}