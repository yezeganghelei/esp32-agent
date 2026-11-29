import machine
import time

# Pin definitions

touch_pads = []

print("Starting touch_demo")
for channel in (4, 5, 6,):
    try:
        touch_pads.append((channel, machine.TouchPad(machine.Pin(channel))))
    except Exception as exc:
        print("TouchPad channel %d init failed:" % channel, exc)
print("Touch pads:", len(touch_pads))

while True:
    if touch_pads:
        for channel, pad in touch_pads:
            try:
                print("touch CH%d raw=%d" % (channel, pad.read()))
            except Exception as exc:
                print("touch CH%d read failed:" % channel, exc)
    time.sleep_ms(500)
