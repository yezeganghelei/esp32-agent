import machine
import time

# Pin definitions
PIN_TX = 17
PIN_RX = 18

print("Starting uart_demo")
uart = machine.UART(1, baudrate=115200, tx=machine.Pin(PIN_TX), rx=machine.Pin(PIN_RX))
print("UART TX=%d RX=%d baud=115200" % (PIN_TX, PIN_RX))

while True:
    time.sleep_ms(2000)
