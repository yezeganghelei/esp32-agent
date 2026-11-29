import machine
import time

# Pin definitions
PIN_MOSI = 11
PIN_MISO = 13
PIN_SCLK = 12
PIN_CS = 10

print("Starting spi_demo")
spi = machine.SPI(2, baudrate=1000000, polarity=0, phase=0, sck=machine.Pin(PIN_SCLK), mosi=machine.Pin(PIN_MOSI), miso=machine.Pin(PIN_MISO))
spi_cs = machine.Pin(PIN_CS, machine.Pin.OUT, value=1)
print("SPI MOSI=%d MISO=%d SCLK=%d CS=%d" % (PIN_MOSI, PIN_MISO, PIN_SCLK, PIN_CS))

while True:
    time.sleep_ms(2000)
