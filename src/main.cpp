#include "mbed.h"
#include <cmath> 

DigitalOut led(LED1);
DigitalIn button(BUTTON1);
I2C i2c(I2C_SDA, I2C_SCL);

const int ADDR = 0x2C << 1;
const float MIN_DELTA = 120.0f;
const float MAX_DELTA = 1200.0f;

int main()
{
    printf("Start programu!\r\n");
    for (int addr = 1; addr < 127; addr++)
    {
        if (i2c.write(addr << 1, NULL, 0) == 0)
        {
            printf("Znaleziono urzadzenie I2C pod adresem: 0x%02X\r\n", addr);
        }
    }

    char cmd1[2] = {0x0B, 0x08}; // Set/Reset ON, zakres +-8G
    int status1 = i2c.write(ADDR, cmd1, 2);
    if (status1 != 0)
    {
        printf("Blad konfiguracji 0x0B: %d\r\n", status1);
    }

    char cmd2[2] = {0x0A, 0xCD}; // Tryb ciagly, 50Hz
    int status2 = i2c.write(ADDR, cmd2, 2);
    if (status2 != 0)
    {
        printf("Blad konfiguracji 0x0A: %d\r\n", status2);
    }
    else
    {
        printf("QMC5883P skonfigurowany poprawnie!\r\n");
    }

    float base_x = 0, base_y = 0, base_z = 0;
    Timer blink_timer;
    blink_timer.start();
    bool calibrated = false;
    while (true)
    {
        char reg = 0x01;
        char data[6];
        i2c.write(ADDR, &reg, 1, true); 
        i2c.read(ADDR, data, 6);        

        int16_t x = (int16_t)((data[1] << 8) | data[0]);
        int16_t y = (int16_t)((data[3] << 8) | data[2]);
        int16_t z = (int16_t)((data[5] << 8) | data[4]);

        if (button == 0)
        {
            calibrated = true;
            base_x = x;
            base_y = y;
            base_z = z;
            printf("Zapisano bazowe wartosci: x=%d, y=%d, z=%d\r\n", x, y, z);
        }
        float dx = x - base_x;
        float dy = y - base_y;
        float dz = z - base_z;
        float delta = sqrtf(dx * dx + dy * dy + dz * dz);

        printf("DATA,%d,%d,%d,%d\r\n", (int)dx, (int)dy, (int)dz, (int)delta);
        
        if (!calibrated || delta < MIN_DELTA)
        {
            led = 0;
        }
        else
        {
            float ratio = (delta - MIN_DELTA) / (MAX_DELTA - MIN_DELTA);
            if (ratio > 1.0f)
                ratio = 1.0f;
            int interval_ms = 500 - (int)(ratio * 470.0f);

            if (chrono::duration_cast<chrono::milliseconds>(blink_timer.elapsed_time()).count() >= interval_ms)
            {
                led = !led;
                blink_timer.reset();
            }
        }

        ThisThread::sleep_for(20ms);
    }
}