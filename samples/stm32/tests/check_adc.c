static void check_adc_vector(const uint16_t input[10])
{
    uint8_t guarded[17];
    int bit;
    memset(guarded, 0xa5, sizeof guarded);
    pack_adc12(input, guarded + 1);
    CHECK(guarded[0] == 0xa5 && guarded[16] == 0xa5);

    /* Read the wire stream MSB first, independently of byte-pair packing. */
    for (bit = 0; bit < 120; ++bit) {
        int actual = (guarded[1 + bit / 8] >> (7 - bit % 8)) & 1;
        int expected = (input[bit / 12] >> (11 - bit % 12)) & 1;
        CHECK(actual == expected);
    }
}

static void check_adc(void)
{
    static const uint16_t vectors[][10] = {
        {0},
        {4095,4095,4095,4095,4095,4095,4095,4095,4095,4095},
        {0,0,1,1,0xabc,0xabc,4094,4094,4095,4095},
        {0,4095,0,4095,0,4095,0,4095,0,4095},
        {4095,0,4095,0,4095,0,4095,0,4095,0}
    };
    uint16_t input[10];
    uint32_t state = 0x51ac1234u;
    size_t n;
    int i;
    for (n = 0; n < sizeof vectors / sizeof vectors[0]; ++n)
        check_adc_vector(vectors[n]);
    puts("PASS ADC zero, full scale, equal pairs and alternating rails");

    for (n = 0; n < 4096; ++n) {
        for (i = 0; i < 10; ++i) {
            /* xorshift32: one new draw for each channel. */
            state ^= state << 13;
            state ^= state >> 17;
            state ^= state << 5;
            input[i] = (uint16_t)(state >> 20);
        }
        check_adc_vector(input);
    }
    puts("PASS ADC 4096 pseudorandom vectors (seed 0x51ac1234)");
}
