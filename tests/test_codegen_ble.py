import pytest

from esp32_agent.codegen import generate_project_result
from esp32_agent.facts import load_chip
from esp32_agent.models import DeviceSpec, ProjectSpec

CHIP = load_chip("esp32s3")


def make_spec(framework, device):
    return ProjectSpec(target="esp32s3", framework=framework, devices=[device])


def ble_device(**params):
    return DeviceSpec(kind="ble_gatt", device="BLE GATT", params=params)


def test_ble_gatt_arduino():
    result = generate_project_result(
        make_spec(
            "arduino",
            ble_device(
                device_name="ESP32-S3-BLE",
                service_uuid16="0xFFE0",
                char_uuid16="0xFFE1",
                initial_value="Hello from ESP32-S3",
            ),
        ),
        CHIP,
    )
    main = result.files["src/main.cpp"]
    assert "#include <BLEDevice.h>" in main
    assert 'BLE_DEVICE_NAME "ESP32-S3-BLE"' in main
    assert "BLEDevice::init(BLE_DEVICE_NAME)" in main
    assert "0000ffe0-0000-1000-8000-00805f9b34fb" in main
    assert "0000ffe1-0000-1000-8000-00805f9b34fb" in main
    assert "BLECharacteristic::PROPERTY_READ" in main
    assert "BLECharacteristic::PROPERTY_WRITE" in main
    assert "BLE2902" in main
    assert "Hello from ESP32-S3" in main
    assert not result.warnings


def test_ble_gatt_espidf():
    result = generate_project_result(
        make_spec("espidf", ble_device()),
        CHIP,
    )
    main = result.files["main/main.c"]
    assert "nimble_port_init()" in main
    assert "ble_gatt_init();" in main
    assert "BLE_GATT_CHR_F_READ" in main
    assert "BLE_GATT_CHR_F_WRITE" in main
    assert "0xFFE0" in main
    assert "0xFFE1" in main
    assert "REQUIRES driver esp_lcd bt nvs_flash" in result.files["main/CMakeLists.txt"]
    sdkconfig = result.files["sdkconfig.defaults"]
    assert "CONFIG_BT_ENABLED=y" in sdkconfig
    assert "CONFIG_BT_NIMBLE_ENABLED=y" in sdkconfig
    assert "CONFIG_BT_NIMBLE_ROLE_PERIPHERAL=y" in sdkconfig
    assert not result.warnings


def test_ble_alias_and_custom_values():
    device = DeviceSpec(
        kind="ble",
        device="BLE",
        params={
            "device_name": "MySensor",
            "service_uuid16": "0xABC0",
            "char_uuid16": 0xABC1,
            "initial_value": "ready",
        },
    )
    result = generate_project_result(make_spec("espidf", device), CHIP)
    main = result.files["main/main.c"]
    assert 'BLE_DEVICE_NAME "MySensor"' in main
    assert "BLE_SERVICE_UUID16 0xABC0" in main
    assert "BLE_CHAR_UUID16 0xABC1" in main
    assert 'BLE_INITIAL_VALUE "ready"' in main


def test_ble_rejects_non_16bit_uuid():
    with pytest.raises(ValueError, match="16-bit"):
        generate_project_result(
            make_spec("espidf", ble_device(service_uuid16="0000ffe0-0000-1000-8000-00805f9b34fb")),
            CHIP,
        )


def test_ble_rejects_too_long_name():
    with pytest.raises(ValueError, match="20"):
        generate_project_result(
            make_spec("arduino", ble_device(device_name="ESP32-S3-BLE-WITH-A-VERY-LONG-NAME")),
            CHIP,
        )
