"""Tests for blob encoding and decoding."""

from __future__ import annotations

from caido_sdk_client.transport.latest.convert.blob import decode_blob, encode_blob


def test_decode_blob_distinguishes_missing_input_from_an_empty_blob() -> None:
    assert decode_blob(None) is None
    assert decode_blob("") == b""


def test_decode_blob_decodes_base64_to_the_original_bytes() -> None:
    assert decode_blob("6Q==") == bytes([0xE9])


def test_encode_blob_encodes_strings_as_utf8() -> None:
    assert encode_blob("é") == "w6k="
    assert encode_blob("€") == "4oKs"


def test_encode_blob_preserves_the_original_bytes_of_a_view() -> None:
    data = bytes([0x61, 0xE9, 0x62])[1:2]
    assert encode_blob(data) == "6Q=="


def test_encode_blob_encodes_large_byte_arrays() -> None:
    assert encode_blob(bytes([0xFF]) * 300_000) == "/" * 400_000
