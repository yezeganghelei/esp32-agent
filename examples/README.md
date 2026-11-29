# Examples

缁熶竴甯冨眬锛?
- `specs/` 鈥?鍏ュ簱鐨勭敓鎴?spec锛坄project.json` 杈撳叆锛夈€?- `esp-idf/<name>/` 鈥?鍏ュ簱鐨?ESP-IDF 绀轰緥銆?- `arduino/<name>/` 鈥?鍏ュ簱鐨?Arduino 绀轰緥銆?- `generated/<framework>/<name>/` 鈥?鏈湴鐢熸垚鐨勫伐绋嬶紙gitignored锛屽彲鐢?spec 閲嶆柊鐢熸垚锛夈€?- `micropython/` 鈥?MicroPython 宸ョ▼锛圥1 鎬荤嚎/WS2812銆丳2 OLED/LCD/浼犳劅鍣ㄩ┍鍔ㄣ€丳3
  WiFi/BLE 宸插疄鐜帮紱鐩告満淇濈暀 IDF/Arduino銆侾1/P2 鐢?spec 鐢熸垚锛孭3 涓?curated 绀轰緥锛夈€?- `esphome/` 鈥?ESPHome YAML 绀轰緥锛圥1 鎬荤嚎/GPIO/WS2812 鐢?spec 鐢熸垚锛?/8
  `esphome config/compile` 閫氳繃锛汷LED/LCD/浼犳劅鍣ㄤ负 P2锛學iFi/BLE/鐩告満涓?P3锛夈€?
鍚屼竴 `<name>` 鍦ㄤ笁绉嶆鏋朵笅淇濇寔涓€鑷达紱宸紓鍙湪婧愮爜鍏ュ彛涓庢瀯寤烘枃浠讹細
ESP-IDF 鐢?`CMakeLists.txt` + `sdkconfig.defaults`锛孉rduino 鐢?`.ino`锛?MicroPython 鏈潵鐢?`main.py`銆?
褰撳墠 `esp-idf/` 涓?`arduino/` 閮藉寘鍚細`ble-gatt`銆乣camera-bringup`銆?`chipinfo`銆乣meminfo`銆乣partition-table`銆乣webcamera`銆乣wifi-softap`銆?`ws2812-orange`銆侫rduino BLE 浣跨敤鏍稿績鑷甫鐨?Bluedroid锛堥潪 NimBLE锛夈€?
## 璁℃暟涓庝袱绫荤洰褰?
- `generated/<framework>/<name>/`锛氬悓涓€鎵?**16 涓?batch spec** 鐨勮緭鍑猴紝褰撳墠
  `espidf` / `arduino` / `micropython` 鍧囦负 **16/16/16**锛坓itignored锛夈€?  - `generated/arduino` 鏄?**PlatformIO** 宸ョ▼锛坄platformio.ini` + `src/main.cpp`锛夛紝
    涓嶆槸 curated `.ino`锛沗examples/arduino` 鎵嶆槸 Arduino CLI 绀轰緥銆?  - `generated/micropython` 鐨?`touch_demo` 浣跨敤 `machine.TouchPad`銆?- `examples/<framework>/`锛氫汉宸?curated 搴旂敤绀轰緥锛?*涓嶆槸** batch 杈撳嚭锛?  - `esp-idf` 9銆乣arduino` 15銆乣micropython` 2锛坄wifi-softap`銆乣ble-gatt`锛夈€?  - Camera/Webcam 鍙繚鐣?ESP-IDF/Arduino锛汳icroPython 鏍囧噯鍥轰欢鏃犵浉鏈虹粦瀹氥€?- `specs/`锛?9 涓緭鍏?= 16 涓?batch spec + 3 涓?seed
  锛坄ble-gatt-s3.json`銆乣camera-qvga.json`銆乣ssd1306-s3.json`锛夈€?  seed 鐢ㄤ簬 curated/鎵嬪姩宸ョ▼锛屼笉璁″叆 generated 鐨?16銆?
鍏ュ簱绀轰緥鏄汉宸ョ淮鎶ょ殑鍙傝€冨疄鐜帮紝codegen **涓嶄細**璇诲彇瀹冧滑锛?鐢熸垚宸ョ▼鐢?`esp32-agent generate <spec> -o examples/generated/<framework>/<name>` 浜у嚭銆?




