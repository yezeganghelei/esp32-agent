"""BLE GATT server generator (Arduino BLEDevice, ESP-IDF NimBLE)."""

from __future__ import annotations

from .base import DeviceGenerator
from ..fragment import CodeFragment, GenerationContext
from ...models import DeviceSpec


def _c_string(value: str) -> str:
    return str(value).replace("\\", "\\\\").replace('"', '\\"')


def _uuid16(device: DeviceSpec, key: str, default: int) -> int:
    value = device.params.get(key, default)
    if isinstance(value, bool):
        raise ValueError(f"{key} must be a 16-bit integer")
    if isinstance(value, int):
        result = value
    else:
        text = str(value).strip().lower().replace("0x", "")
        if len(text) != 4:
            raise ValueError(f"{key} must be a 16-bit UUID, e.g. 0xFFE0")
        result = int(text, 16)
    if not 0 <= result <= 0xFFFF:
        raise ValueError(f"{key} must be 0..0xFFFF")
    return result


def _params(device: DeviceSpec):
    name = str(device.params.get("device_name", "ESP32-S3-BLE"))
    if len(name) > 20:
        raise ValueError("ble_gatt device_name must be <= 20 characters for advertising")
    service = _uuid16(device, "service_uuid16", 0xFFE0)
    characteristic = _uuid16(device, "char_uuid16", 0xFFE1)
    initial = str(device.params.get("initial_value", "Hello from ESP32-S3"))
    if len(initial) > 63:
        raise ValueError("ble_gatt initial_value must be <= 63 characters")
    return name, service, characteristic, initial


def _uuid128(value: int) -> str:
    return f"0000{value:04x}-0000-1000-8000-00805f9b34fb"


class BleGattGenerator(DeviceGenerator):
    kind = "ble_gatt"
    aliases = ("ble", "ble_server")

    def arduino(self, ctx: GenerationContext) -> CodeFragment:
        name, service, characteristic, initial = _params(ctx.device)
        frag = CodeFragment()
        frag.includes.extend(
            [
                "#include <BLEDevice.h>",
                "#include <BLEServer.h>",
                "#include <BLEUtils.h>",
                "#include <BLE2902.h>",
            ]
        )
        frag.defines.extend(
            [
                f'#define BLE_DEVICE_NAME "{_c_string(name)}"',
                f'#define BLE_SERVICE_UUID "{_uuid128(service)}"',
                f'#define BLE_CHAR_UUID "{_uuid128(characteristic)}"',
                f'#define BLE_INITIAL_VALUE "{_c_string(initial)}"',
            ]
        )
        frag.globals.append(
            """static BLEServer *s_ble_server = nullptr;
static BLECharacteristic *s_ble_char = nullptr;
static volatile bool s_ble_connected = false;

class BleServerCallbacks : public BLEServerCallbacks {
    void onConnect(BLEServer *server) override {
        (void)server;
        s_ble_connected = true;
        Serial.println("phone connected");
    }
    void onDisconnect(BLEServer *server) override {
        (void)server;
        s_ble_connected = false;
        Serial.println("phone disconnected; advertising again");
        BLEDevice::startAdvertising();
    }
};

class BleCharCallbacks : public BLECharacteristicCallbacks {
    void onWrite(BLECharacteristic *chr) override {
        String value = chr->getValue();
        Serial.printf("phone wrote: %s\\n", value.c_str());
    }
};"""
        )
        frag.setup.extend(
            [
                "BLEDevice::init(BLE_DEVICE_NAME);",
                "s_ble_server = BLEDevice::createServer();",
                "s_ble_server->setCallbacks(new BleServerCallbacks());",
                "BLEService *ble_service = s_ble_server->createService(BLE_SERVICE_UUID);",
                "s_ble_char = ble_service->createCharacteristic(",
                "    BLE_CHAR_UUID,",
                "    BLECharacteristic::PROPERTY_READ |",
                "    BLECharacteristic::PROPERTY_WRITE |",
                "    BLECharacteristic::PROPERTY_NOTIFY);",
                "s_ble_char->setValue(BLE_INITIAL_VALUE);",
                "s_ble_char->setCallbacks(new BleCharCallbacks());",
                "s_ble_char->addDescriptor(new BLE2902());",
                "ble_service->start();",
                "BLEAdvertising *ble_adv = BLEDevice::getAdvertising();",
                "ble_adv->addServiceUUID(BLE_SERVICE_UUID);",
                "ble_adv->setScanResponse(true);",
                "ble_adv->start();",
                'Serial.println("BLE advertising as " BLE_DEVICE_NAME);',
            ]
        )
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-ble-gatt/SKILL.md"
        )
        return frag

    def espidf(self, ctx: GenerationContext) -> CodeFragment:
        name, service, characteristic, initial = _params(ctx.device)
        frag = CodeFragment()
        frag.includes.extend(
            [
                "#include <string.h>",
                '#include "esp_log.h"',
                '#include "freertos/FreeRTOS.h"',
                '#include "freertos/task.h"',
                '#include "nimble/nimble_port.h"',
                '#include "nimble/nimble_port_freertos.h"',
                '#include "host/ble_hs.h"',
                '#include "host/ble_hs_adv.h"',
                '#include "host/ble_uuid.h"',
                '#include "host/util/util.h"',
                '#include "os/os_mbuf.h"',
                '#include "services/gap/ble_svc_gap.h"',
                '#include "services/gatt/ble_svc_gatt.h"',
                '#include "nvs_flash.h"',
            ]
        )
        frag.defines.extend(
            [
                f'#define BLE_DEVICE_NAME "{_c_string(name)}"',
                f"#define BLE_SERVICE_UUID16 0x{service:04X}",
                f"#define BLE_CHAR_UUID16 0x{characteristic:04X}",
                f'#define BLE_INITIAL_VALUE "{_c_string(initial)}"',
            ]
        )
        frag.globals.append(
            """static const char *BLE_TAG = "ble_gatt";
static uint8_t s_ble_addr_type;
static uint16_t s_ble_char_handle;
static uint8_t s_ble_value[64] = BLE_INITIAL_VALUE;
static ble_uuid16_t s_ble_svc_uuid = BLE_UUID16_INIT(BLE_SERVICE_UUID16);
static ble_uuid16_t s_ble_chr_uuid = BLE_UUID16_INIT(BLE_CHAR_UUID16);"""
        )
        frag.init_functions.append(
            """static void ble_advertise(void);

static int ble_gatt_access(uint16_t conn_handle, uint16_t attr_handle,
                           struct ble_gatt_access_ctxt *ctxt, void *arg)
{
    (void)conn_handle;
    (void)attr_handle;
    (void)arg;

    switch (ctxt->op) {
    case BLE_GATT_ACCESS_OP_READ_CHR:
        return os_mbuf_append(ctxt->om, s_ble_value, strlen((char *)s_ble_value));
    case BLE_GATT_ACCESS_OP_WRITE_CHR: {
        uint16_t len = OS_MBUF_PKTLEN(ctxt->om);
        if (len >= sizeof(s_ble_value)) {
            len = sizeof(s_ble_value) - 1;
        }
        int rc = ble_hs_mbuf_to_flat(ctxt->om, s_ble_value, len, NULL);
        if (rc == 0) {
            s_ble_value[len] = '\\0';
            ESP_LOGI(BLE_TAG, "phone wrote: %s", s_ble_value);
        }
        return rc;
    }
    default:
        return BLE_ATT_ERR_UNLIKELY;
    }
}

static const struct ble_gatt_chr_def ble_gatt_chrs[] = {
    {
        .uuid = &s_ble_chr_uuid.u,
        .access_cb = ble_gatt_access,
        .flags = BLE_GATT_CHR_F_READ | BLE_GATT_CHR_F_WRITE | BLE_GATT_CHR_F_NOTIFY,
        .val_handle = &s_ble_char_handle,
    },
    { 0 },
};

static const struct ble_gatt_svc_def ble_gatt_svcs[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &s_ble_svc_uuid.u,
        .characteristics = ble_gatt_chrs,
    },
    { 0 },
};

static int ble_gap_event(struct ble_gap_event *event, void *arg)
{
    (void)arg;
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            ESP_LOGI(BLE_TAG, "phone connected");
        } else {
            ESP_LOGW(BLE_TAG, "connect failed; advertising again");
            ble_advertise();
        }
        return 0;
    case BLE_GAP_EVENT_DISCONNECT:
        ESP_LOGI(BLE_TAG, "phone disconnected; advertising again");
        ble_advertise();
        return 0;
    case BLE_GAP_EVENT_ADV_COMPLETE:
        ble_advertise();
        return 0;
    default:
        return 0;
    }
}

static void ble_advertise(void)
{
    struct ble_hs_adv_fields fields;
    memset(&fields, 0, sizeof(fields));
    fields.flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    fields.uuids16 = &s_ble_svc_uuid;
    fields.num_uuids16 = 1;
    fields.uuids16_is_complete = 1;

    const char *name = ble_svc_gap_device_name();
    fields.name = (uint8_t *)name;
    fields.name_len = (uint8_t)strlen(name);
    fields.name_is_complete = 1;

    int rc = ble_gap_adv_set_fields(&fields);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "adv fields failed: rc=%d", rc);
        return;
    }

    struct ble_gap_adv_params adv_params;
    memset(&adv_params, 0, sizeof(adv_params));
    adv_params.conn_mode = BLE_GAP_CONN_MODE_UND;
    adv_params.disc_mode = BLE_GAP_DISC_MODE_GEN;
    rc = ble_gap_adv_start(s_ble_addr_type, NULL, BLE_HS_FOREVER,
                           &adv_params, ble_gap_event, NULL);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "adv start failed: rc=%d", rc);
    } else {
        ESP_LOGI(BLE_TAG, "advertising as \\"%s\\"", BLE_DEVICE_NAME);
    }
}

static void ble_on_sync(void)
{
    int rc = ble_hs_util_ensure_addr(0);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "ensure addr failed: rc=%d", rc);
        return;
    }
    rc = ble_hs_id_infer_auto(0, &s_ble_addr_type);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "infer addr failed: rc=%d", rc);
        return;
    }
    uint8_t addr[6] = {0};
    ble_hs_id_copy_addr(s_ble_addr_type, addr, NULL);
    ESP_LOGI(BLE_TAG, "BLE address %02x:%02x:%02x:%02x:%02x:%02x",
             addr[5], addr[4], addr[3], addr[2], addr[1], addr[0]);
    ble_advertise();
}

static void ble_on_reset(int reason)
{
    ESP_LOGW(BLE_TAG, "host reset, reason=%d", reason);
}

static void ble_host_task(void *param)
{
    (void)param;
    nimble_port_run();
    nimble_port_freertos_deinit();
}

static void ble_gatt_init(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    ESP_ERROR_CHECK(nimble_port_init());
    ble_hs_cfg.sync_cb = ble_on_sync;
    ble_hs_cfg.reset_cb = ble_on_reset;

    ble_svc_gap_init();
    ble_svc_gatt_init();

    int rc = ble_gatts_count_cfg(ble_gatt_svcs);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "gatt count failed: rc=%d", rc);
        return;
    }
    rc = ble_gatts_add_svcs(ble_gatt_svcs);
    if (rc != 0) {
        ESP_LOGE(BLE_TAG, "gatt add failed: rc=%d", rc);
        return;
    }
    rc = ble_svc_gap_device_name_set(BLE_DEVICE_NAME);
    if (rc != 0) {
        ESP_LOGW(BLE_TAG, "set name failed: rc=%d", rc);
    }
    ESP_LOGI(BLE_TAG, "starting NimBLE; service=0x%04X char=0x%04X",
             BLE_SERVICE_UUID16, BLE_CHAR_UUID16);
    nimble_port_freertos_init(ble_host_task);
}"""
        )
        frag.setup.append("ble_gatt_init();")
        frag.idf_requires.extend(["bt", "nvs_flash"])
        frag.sdkconfig.extend(
            [
                "CONFIG_BT_ENABLED=y",
                "CONFIG_BT_NIMBLE_ENABLED=y",
                "CONFIG_BT_NIMBLE_ROLE_PERIPHERAL=y",
                "CONFIG_BT_NIMBLE_ROLE_BROADCASTER=y",
                "CONFIG_BT_NIMBLE_ROLE_CENTRAL=n",
                "CONFIG_BT_NIMBLE_ROLE_OBSERVER=n",
                "CONFIG_BT_NIMBLE_NVS_PERSIST=y",
                "CONFIG_BT_NIMBLE_ATT_PREFERRED_MTU=256",
            ]
        )
        frag.references.append(
            "skills/corpus/esp32-agent-skills/esp32-ble-gatt/SKILL.md"
        )
        return frag
