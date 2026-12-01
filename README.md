# Wykrywacz Metalu (STM32 + QMC5883P)

## Podłączenie (GY-271 -> Nucleo-F446RE)
- VCC -> 3.3V
- GND -> GND
- SDA -> D14 (I2C_SDA)
- SCL -> D15 (I2C_SCL)

## Uruchomienie
1. Wgraj firmware na płytkę przez PlatformIO (`src/main.cpp`).
2. Zainstaluj zależności Pythona: `pip install -r requirements.txt`
3. Zmień numer portu `COM` w `visualizer.py` i uruchom: `python visualizer.py`
4. Wciśnij niebieski przycisk `B1` na płytce lub `TARA` na ekranie, aby wyzerować tło.
