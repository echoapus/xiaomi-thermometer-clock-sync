"""Unit tests for the pure protocol helpers (no Bluetooth hardware needed)."""

import argparse

import pytest

from xiaomi_thermometer_clock_sync import (
    SensorReading,
    mac_address,
    pack_time,
    parse_mibeacon,
    parse_tz,
    unpack_sensor,
    unpack_time,
)


def test_pack_unpack_time_roundtrip():
    for ts, tz in [(1700000000, 8), (0, -12), (2**32 - 1, 14), (1700000000, -5)]:
        assert unpack_time(pack_time(ts, tz)) == (ts, tz)


def test_unpack_time_too_short():
    with pytest.raises(ValueError):
        unpack_time(b"\x01\x02\x03")


def test_unpack_sensor():
    raw = (2150).to_bytes(2, "little", signed=True) + bytes([55])
    reading = unpack_sensor(raw)
    assert reading == SensorReading(temperature=21.5, humidity=55)


def test_unpack_sensor_too_short():
    with pytest.raises(ValueError):
        unpack_sensor(b"\x01\x02")


def test_parse_mibeacon():
    data = (0x0858).to_bytes(2, "little") + (0x045B).to_bytes(2, "little") + bytes([7])
    beacon = parse_mibeacon(data)
    assert beacon.frame_ctrl == 0x0858
    assert beacon.product_id == 0x045B
    assert beacon.counter == 7
    assert beacon.encrypted is True  # bit 0x08 is set in 0x0858


def test_parse_mibeacon_too_short():
    assert parse_mibeacon(b"\x01\x02") is None


@pytest.mark.parametrize(
    "value,expected",
    [("+8", 8), ("-5", -5), ("8", 8), ("UTC+8", 8), ("GMT-5", -5), ("Asia/Taipei", 8)],
)
def test_parse_tz_valid(value, expected):
    assert parse_tz(value) == expected


def test_parse_tz_rejects_fractional_offset():
    with pytest.raises(argparse.ArgumentTypeError):
        parse_tz("Asia/Kolkata")  # UTC+5:30, not a whole hour


def test_parse_tz_rejects_out_of_range():
    with pytest.raises(argparse.ArgumentTypeError):
        parse_tz("20")


def test_parse_tz_rejects_unknown_zone():
    with pytest.raises(argparse.ArgumentTypeError):
        parse_tz("Not/AZone")


def test_mac_address_normalizes_case():
    assert mac_address("aa:bb:cc:dd:ee:ff") == "AA:BB:CC:DD:EE:FF"


def test_mac_address_rejects_invalid():
    with pytest.raises(argparse.ArgumentTypeError):
        mac_address("not-a-mac")
