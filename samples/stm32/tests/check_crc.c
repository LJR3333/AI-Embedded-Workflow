/* Independent reflected CRC-16/MODBUS reference, without a lookup table. */
static uint16_t crc_bitwise(const uint8_t *data, uint16_t len)
{
    unsigned crc = 0xffffu;
    int bit;
    while (len--) {
        crc ^= *data++;
        for (bit = 0; bit < 8; ++bit)
            crc = (crc >> 1) ^ ((crc & 1u) ? 0xa001u : 0u);
    }
    return (uint16_t)crc;
}

static void check_crc(void)
{
    uint8_t ramp[256];
    uint16_t i;
    CHECK(crc_bitwise((const uint8_t *)"123456789", 9) == 0x4b37);
    for (i = 0; i < 256; ++i) {
        ramp[i] = (uint8_t)i;
        CHECK(crc16_modbus(&ramp[i], 1) == crc_bitwise(&ramp[i], 1));
    }
    /* Prefixes include all three telemetry CRC lengths (18, 19, 23). */
    for (i = 2; i <= 256; ++i)
        CHECK(crc16_modbus(ramp, i) == crc_bitwise(ramp, i));
    puts("PASS CRC-16/MODBUS bitwise oracle, 256 single bytes, 255 prefixes");
}
