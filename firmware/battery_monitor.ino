/*
 * battery_monitor.ino - ESP32 battery telemetry sketch
 *
 * NOT HARDWARE-VALIDATED. Written and reviewed on a laptop only;
 * pin choices, ADC scaling and the shunt value below are starting
 * points that must be checked against a real board and a multimeter
 * before trusting any number this prints.
 *
 * Wiring assumed:
 *   - Cell voltage via divider (100k / 100k) into GPIO34 (ADC1)
 *   - Current via 0.1 ohm shunt + INA219-style amp approximated by a
 *     second ADC channel on GPIO35 with a gain constant - replace
 *     with a real INA219 over I2C for anything serious.
 *   - NTC thermistor divider into GPIO32.
 *
 * Output: one JSON line per second on Serial at 115200 baud, e.g.
 * {"t_s":12,"voltage":3.912,"current_ma":480.0,"temp_c":28.4,"soc_percent":71.2}
 * The Python host (battery_monitor/cli.py analyse) reads the same
 * fields from a CSV log.
 */

#include <Arduino.h>
#include <math.h>

static const int PIN_VBAT = 34;
static const int PIN_ISENSE = 35;
static const int PIN_NTC = 32;

static const float ADC_REF_V = 3.3f;
static const float ADC_MAX = 4095.0f;
static const float DIVIDER_RATIO = 2.0f;      // 100k/100k
static const float SHUNT_OHM = 0.1f;
static const float AMP_GAIN = 50.0f;          // placeholder - calibrate!
static const float CAPACITY_MAH = 3000.0f;

static float socPercent = 90.0f;              // seed from OCV at boot ideally
static unsigned long lastMs = 0;

static float readVoltage() {
  int raw = analogRead(PIN_VBAT);
  return (raw / ADC_MAX) * ADC_REF_V * DIVIDER_RATIO;
}

static float readCurrentMa() {
  // Positive = discharging. Offset calibration at zero current is
  // essential on real hardware and is NOT done here.
  int raw = analogRead(PIN_ISENSE);
  float senseV = (raw / ADC_MAX) * ADC_REF_V;
  return (senseV / AMP_GAIN) / SHUNT_OHM * 1000.0f;
}

static float readTempC() {
  int raw = analogRead(PIN_NTC);
  if (raw <= 0 || raw >= (int)ADC_MAX) return NAN;
  float r = 10000.0f * raw / (ADC_MAX - raw);       // 10k series resistor
  float steinhart = logf(r / 10000.0f) / 3950.0f + 1.0f / 298.15f;
  return 1.0f / steinhart - 273.15f;
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  lastMs = millis();
}

void loop() {
  unsigned long now = millis();
  float dtS = (now - lastMs) / 1000.0f;
  lastMs = now;

  float voltage = readVoltage();
  float currentMa = readCurrentMa();
  float tempC = readTempC();

  // Coulomb counting, same sign convention as the Python host.
  socPercent -= 100.0f * (currentMa * dtS / 3600.0f) / CAPACITY_MAH;
  if (socPercent > 100.0f) socPercent = 100.0f;
  if (socPercent < 0.0f) socPercent = 0.0f;

  Serial.printf("{\"t_s\":%lu,\"voltage\":%.3f,\"current_ma\":%.1f,"
                "\"temp_c\":%.1f,\"soc_percent\":%.1f}\n",
                now / 1000UL, voltage, currentMa, tempC, socPercent);
  delay(1000);
}
