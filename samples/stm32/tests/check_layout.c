/* Wire offsets and widths in bytes, independent of compiler packing. */
#define CHECK_FIELD(T, member, offset, width) { \
    CHECK(offsetof(T, member) == offset); \
    CHECK(sizeof(((T *)0)->member) == width); \
}

#define CHECK_PREFIX(T) { \
    CHECK_FIELD(T, header,    0, 2); \
    CHECK_FIELD(T, type,      2, 1); \
    CHECK_FIELD(T, seq,       3, 1); \
    CHECK_FIELD(T, timestamp, 4, 4); \
}

static void check_layout(void)
{
    CHECK_PREFIX(tx_adc_packet_t);
    CHECK_FIELD(tx_adc_packet_t, adc_packed, 8, 15);
    CHECK_FIELD(tx_adc_packet_t, crc16,     23,  2);
    CHECK_FIELD(tx_adc_packet_t, tail,      25,  2);

    CHECK_PREFIX(tx_nav_packet_t);
    CHECK_FIELD(tx_nav_packet_t, roll,         8, 2);
    CHECK_FIELD(tx_nav_packet_t, pitch,       10, 2);
    CHECK_FIELD(tx_nav_packet_t, yaw,         12, 2);
    CHECK_FIELD(tx_nav_packet_t, lat_accel,   14, 2);
    CHECK_FIELD(tx_nav_packet_t, longi_accel, 16, 2);
    CHECK_FIELD(tx_nav_packet_t, crc16,       18, 2);
    CHECK_FIELD(tx_nav_packet_t, tail,        20, 2);

    CHECK_PREFIX(tx_motor_packet_t);
    CHECK_FIELD(tx_motor_packet_t, motor_temp,  8, 1);
    CHECK_FIELD(tx_motor_packet_t, motor_rpm,   9, 2);
    CHECK_FIELD(tx_motor_packet_t, torque,     11, 1);
    CHECK_FIELD(tx_motor_packet_t, throttle,   12, 1);
    CHECK_FIELD(tx_motor_packet_t, voltage,    13, 2);
    CHECK_FIELD(tx_motor_packet_t, current,    15, 2);
    CHECK_FIELD(tx_motor_packet_t, speed,      17, 2);
    CHECK_FIELD(tx_motor_packet_t, crc16,      19, 2);
    CHECK_FIELD(tx_motor_packet_t, tail,       21, 2);

    puts("PASS ADC, NAV and MOTOR field offsets and widths");
}

#undef CHECK_PREFIX
#undef CHECK_FIELD
