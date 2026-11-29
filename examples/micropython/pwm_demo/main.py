import machine
import time

# Pin definitions
PIN_PWM = 6

print("Starting pwm_demo")
pwm_6 = machine.PWM(machine.Pin(PIN_PWM), freq=1000, duty_u16=32768)
print("PWM GPIO6 freq=1000 duty=50%")

while True:
    time.sleep_ms(2000)
