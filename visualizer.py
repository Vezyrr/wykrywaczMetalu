import csv
import time
from collections import deque
import serial
import matplotlib.pyplot as plt
from matplotlib.widgets import Button

PORT = "COM9"
BAUD_RATE = 9600
HISTORIA_N = 150      # Liczba próbek widocznych na ekranie
PROG_MIN_DELTA = 120  # Linia odniesienia na górnym wykresie


def main():
    print(f"Łączenie z {PORT} ({BAUD_RATE} baud)...")
    ser = serial.Serial(PORT, BAUD_RATE, timeout=0.5)
    time.sleep(1.0)
    ser.reset_input_buffer()

    hist_dx = deque([0] * HISTORIA_N, maxlen=HISTORIA_N)
    hist_dy = deque([0] * HISTORIA_N, maxlen=HISTORIA_N)
    hist_dz = deque([0] * HISTORIA_N, maxlen=HISTORIA_N)
    hist_delta = deque([0] * HISTORIA_N, maxlen=HISTORIA_N)

    # Programowy offset (TARA w Pythonie, gdybyś nie chciał sięgać do przycisku B1)
    offset = [0, 0, 0]
    ostatnie_surowe = [0, 0, 0]

    plt.ion()
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    fig.canvas.manager.set_window_title("Wykrywacz Metali STM32 - Podgląd na żywo")
    plt.subplots_adjust(bottom=0.14, hspace=0.22)

    # --- GÓRNY WYKRES: Delta ---
    linia_delta, = ax1.plot(hist_delta, color="#d62728", linewidth=2.4, label="Delta: 0")
    ax1.axhline(PROG_MIN_DELTA, color="#555555", linestyle="--", linewidth=1.2, label=f"Próg ({PROG_MIN_DELTA})")
    ax1.set_ylim(0, 1500)
    ax1.set_ylabel("Siła sygnału (Delta)", fontsize=10, fontweight="bold")
    ax1.set_title("Wykrywacz metali QMC5883P — Odchyłka pola magnetycznego", fontsize=12, fontweight="bold")
    leg1 = ax1.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.9)
    ax1.grid(True, linestyle=":", alpha=0.6)

    # --- DOLNY WYKRES: Osie dX, dY, dZ ---
    ax2.axhline(0, color="black", linestyle="-", linewidth=1.0, alpha=0.5)  # Wyraźna linia zera
    linia_dx, = ax2.plot(hist_dx, color="#1f77b4", linewidth=1.8, label="dX: 0")
    linia_dy, = ax2.plot(hist_dy, color="#2ca02c", linewidth=1.8, label="dY: 0")
    linia_dz, = ax2.plot(hist_dz, color="#ff7f0e", linewidth=1.8, label="dZ: 0")
    ax2.set_ylim(-500, 500)
    ax2.set_ylabel("Składowe osi [raw]", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Ostatnie próbki (czas →)", fontsize=10)
    leg2 = ax2.legend(loc="upper left", ncol=3, frameon=True, facecolor="white", framealpha=0.95)
    ax2.grid(True, linestyle=":", alpha=0.6)

    # --- Przycisk TARA na dole okna ---
    ax_btn = plt.axes([0.80, 0.02, 0.15, 0.05])
    btn_tara = Button(ax_btn, "TARA (Zeruj)", color="#f0f0f0", hovercolor="#d9edf7")

    def zeruj_tlo(event):
        offset[0] = ostatnie_surowe[0]
        offset[1] = ostatnie_surowe[1]
        offset[2] = ostatnie_surowe[2]
        hist_dx.extend([0] * HISTORIA_N)
        hist_dy.extend([0] * HISTORIA_N)
        hist_dz.extend([0] * HISTORIA_N)
        hist_delta.extend([0] * HISTORIA_N)
        print(f"[PC] Wyzerowano tło (offset: {offset})")

    btn_tara.on_clicked(zeruj_tlo)

    with open("pomiary_metal.csv", mode="w", newline="", encoding="utf-8") as plik_csv:
        writer = csv.writer(plik_csv)
        writer.writerow(["czas_s", "dx", "dy", "dz", "delta"])
        start_time = time.time()

        print("Start wizualizacji! Wciśnij B1 na płytce lub kliknij 'TARA (Zeruj)' na ekranie.")
        try:
            while plt.fignum_exists(fig.number):
                nowe_dane = False
                while ser.in_waiting:
                    linia = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not linia.startswith("DATA,"):
                        if linia:
                            print(f"[STM32] {linia}")
                            # Jeśli wciśnięto fizyczny przycisk B1 na STM32, resetujemy offset PC
                            if "Zapisano bazowe" in linia:
                                offset = [0, 0, 0]
                        continue

                    czesci = linia.split(",")
                    if len(czesci) == 5:
                        try:
                            raw_dx = int(czesci[1])
                            raw_dy = int(czesci[2])
                            raw_dz = int(czesci[3])
                            ostatnie_surowe = [raw_dx, raw_dy, raw_dz]

                            dx = raw_dx - offset[0]
                            dy = raw_dy - offset[1]
                            dz = raw_dz - offset[2]
                            delta = int((dx**2 + dy**2 + dz**2) ** 0.5)

                            hist_dx.append(dx)
                            hist_dy.append(dy)
                            hist_dz.append(dz)
                            hist_delta.append(delta)

                            writer.writerow([round(time.time() - start_time, 3), dx, dy, dz, delta])
                            nowe_dane = True
                        except ValueError:
                            pass

                if nowe_dane:
                    linia_delta.set_ydata(hist_delta)
                    linia_dx.set_ydata(hist_dx)
                    linia_dy.set_ydata(hist_dy)
                    linia_dz.set_ydata(hist_dz)

                    # Aktualizacja bieżących liczb w legendach
                    leg1.get_texts()[0].set_text(f"Delta: {hist_delta[-1]}")
                    leg2.get_texts()[0].set_text(f"dX: {hist_dx[-1]}")
                    leg2.get_texts()[1].set_text(f"dY: {hist_dy[-1]}")
                    leg2.get_texts()[2].set_text(f"dZ: {hist_dz[-1]}")

                    # Dynamiczna skala górnego wykresu
                    max_d = max(max(hist_delta) * 1.25, 600)
                    ax1.set_ylim(0, max_d)

                    # Dynamiczna, symetryczna skala dolnego wykresu (min. +-300, żeby szum nie wyglądał jak trzęsienie ziemi)
                    wszystkie_osie = list(hist_dx) + list(hist_dy) + list(hist_dz)
                    zakres_osi = max(max(abs(v) for v in wszystkie_osie) * 1.25, 300)
                    ax2.set_ylim(-zakres_osi, zakres_osi)

                plt.pause(0.02)

        except KeyboardInterrupt:
            print("\nZatrzymano przez użytkownika.")
        finally:
            ser.close()
            print("Zamknięto port COM9.")


if __name__ == "__main__":
    main()