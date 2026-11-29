import machine
import time

# Pin definitions
PIN_ADC = 1

print("Starting adc_demo")
adc_1 = machine.ADC(machine.Pin(PIN_ADC))
adc_1.atten(machine.ADC.ATTN_11DB)
print("ADC GPIO%d value=%d" % (PIN_ADC, adc_1.read_u16()))

while True:
    time.sleep_ms(2000)
