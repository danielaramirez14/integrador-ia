// control.ino - lee los tres sensores y obedece las ordenes que llegan de Python
//
// Manda igual que sensor.ino:   rojo,verde,azul,distancia_cm,superficie
// Recibe un caracter por orden y prende un LED:
//   '1' -> LED rojo  (color rojo,  tamano chica,   estado lisa)
//   '2' -> LED verde (color verde, tamano mediana, estado marcada)
//   '3' -> LED azul  (color azul,  tamano grande,  estado rayada)
//   'X' -> RECHAZO (semana 13): pieza rara o de baja confianza, prende los 3 LEDs
//   '0' -> reposo (todos apagados)

// TCS3200
const int PIN_TCS_S0  = 4;
const int PIN_TCS_S1  = 5;
const int PIN_TCS_S2  = 6;
const int PIN_TCS_S3  = 7;
const int PIN_TCS_OUT = 8;
// HC-SR04
const int PIN_HC_TRIG = 9;
const int PIN_HC_ECHO = 10;
// TCRT5000
const int PIN_TCRT = A0;
// Actuador: tres LEDs (cada uno con resistencia de 220 ohm a GND)
const int PIN_LED_ROJO  = 2;
const int PIN_LED_VERDE = 3;
const int PIN_LED_AZUL  = 11;

void setup() {
  Serial.begin(115200);

  pinMode(PIN_TCS_S0, OUTPUT);
  pinMode(PIN_TCS_S1, OUTPUT);
  pinMode(PIN_TCS_S2, OUTPUT);
  pinMode(PIN_TCS_S3, OUTPUT);
  pinMode(PIN_TCS_OUT, INPUT);
  digitalWrite(PIN_TCS_S0, HIGH);   // escala de frecuencia al 20 %
  digitalWrite(PIN_TCS_S1, LOW);

  pinMode(PIN_HC_TRIG, OUTPUT);
  pinMode(PIN_HC_ECHO, INPUT);
  digitalWrite(PIN_HC_TRIG, LOW);

  pinMode(PIN_LED_ROJO, OUTPUT);
  pinMode(PIN_LED_VERDE, OUTPUT);
  pinMode(PIN_LED_AZUL, OUTPUT);
  apagarLeds();                     // arranca en reposo
}

void apagarLeds() {
  digitalWrite(PIN_LED_ROJO, LOW);
  digitalWrite(PIN_LED_VERDE, LOW);
  digitalWrite(PIN_LED_AZUL, LOW);
}

void prenderTodos() {               // rechazo: los 3 LEDs a la vez
  digitalWrite(PIN_LED_ROJO, HIGH);
  digitalWrite(PIN_LED_VERDE, HIGH);
  digitalWrite(PIN_LED_AZUL, HIGH);
}

void prenderLed(int pin) {
  apagarLeds();                     // solo un LED prendido a la vez
  digitalWrite(pin, HIGH);
}

unsigned long leerCanal(int s2, int s3) {
  digitalWrite(PIN_TCS_S2, s2);
  digitalWrite(PIN_TCS_S3, s3);
  delayMicroseconds(200);
  return pulseIn(PIN_TCS_OUT, LOW, 30000);
}

float leerDistancia() {
  digitalWrite(PIN_HC_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_HC_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_HC_TRIG, LOW);
  unsigned long duracion = pulseIn(PIN_HC_ECHO, HIGH, 30000);
  if (duracion == 0) {
    return -1.0;
  }
  return duracion * 0.0343 / 2.0;
}

void loop() {
  // 1. Seguir mandando las lecturas, igual que sensor.ino
  unsigned long rojo  = leerCanal(LOW, LOW);
  unsigned long verde = leerCanal(HIGH, HIGH);
  unsigned long azul  = leerCanal(LOW, HIGH);
  float distancia = leerDistancia();
  int superficie = analogRead(PIN_TCRT);

  Serial.print(rojo);       Serial.print(",");
  Serial.print(verde);      Serial.print(",");
  Serial.print(azul);       Serial.print(",");
  Serial.print(distancia, 2); Serial.print(",");
  Serial.println(superficie);

  // 2. Si llego una orden de Python, obedecerla
  if (Serial.available() > 0) {
    char orden = Serial.read();
    switch (orden) {
      case '1': prenderLed(PIN_LED_ROJO);  break;
      case '2': prenderLed(PIN_LED_VERDE); break;
      case '3': prenderLed(PIN_LED_AZUL);  break;
      case 'X': prenderTodos();            break;   // rechazo
      case '0': apagarLeds();              break;
    }
  }

  delay(15);   // el mismo que sensor.ino: misma frecuencia de muestreo
}
