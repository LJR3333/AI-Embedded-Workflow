#ifndef APP_TYPES_H
#define APP_TYPES_H

#include <stdint.h>

#define ADC_CH_DISP_1     0
#define ADC_CH_DISP_2     1
#define ADC_CH_DISP_3     2
#define ADC_CH_DISP_4     3
#define ADC_CH_DISP_5     4
#define ADC_CH_ANG_0      5
#define ADC_CH_PRES_0     6
#define ADC_CH_PRES_1     7
#define ADC_CH_PRES_2     8
#define ADC_CH_PRES_3     9

typedef struct {
    uint32_t id;
    uint8_t  data[8];
    uint8_t  dlc;
    uint32_t tick;
} can_frame_t;

typedef struct {
    float accel[3];
    float gyro[3];

    uint32_t tick;
    uint8_t  updated;
} imu_data_t;

typedef struct {
    double lat, lon;
    float  speed;
    float  heading;
    float  alt;
    uint8_t fix_quality;
    uint8_t sats;
    uint32_t tick;
} gps_data_t;

#define GPS_PDU_SIZE 1024
typedef struct {
    uint8_t buf[GPS_PDU_SIZE];
    uint16_t len;
} gps_pdu_t;

typedef struct {
    float roll, pitch, yaw;
    float speed, heading;

    uint8_t  motor_temp;
    uint16_t motor_rpm;
    uint8_t  torque;
    uint8_t  throttle;
    uint16_t voltage;
    uint16_t current;
    int16_t  lat_accel;
    int16_t  longi_accel;

    uint32_t tick;
    uint8_t gps_valid;
} nav_result_t;

#define ADC_CH_COUNT 10
typedef struct {
    uint16_t raw[ADC_CH_COUNT];
    uint32_t tick;
} adc_data_t;

#pragma pack(1)
typedef struct {
    uint16_t header;
    uint8_t  type;
    uint8_t  seq;
    uint32_t timestamp;
    uint8_t  adc_packed[15];
    uint16_t crc16;
    uint16_t tail;
} tx_adc_packet_t;

typedef struct {
    uint16_t header;
    uint8_t  type;
    uint8_t  seq;
    uint32_t timestamp;
    int16_t  roll, pitch, yaw;
    int16_t  lat_accel;
    int16_t  longi_accel;
    uint16_t crc16;
    uint16_t tail;
} tx_nav_packet_t;

typedef struct {
    uint16_t header;
    uint8_t  type;
    uint8_t  seq;
    uint32_t timestamp;
    uint8_t  motor_temp;
    uint16_t motor_rpm;
    uint8_t  torque;
    uint8_t  throttle;
    uint16_t voltage;
    uint16_t current;
    int16_t  speed;
    uint16_t crc16;
    uint16_t tail;
} tx_motor_packet_t;
#pragma pack()

#define EVT_IMU_READY   (1 << 0)
#define EVT_GPS_READY   (1 << 1)
#define EVT_ADC_READY   (1 << 2)

#define CAN2_ID_IMU_0    0x110
#define CAN2_ID_IMU_1    0x111
#define CAN2_ID_IMU_2    0x112
#define CAN2_ID_IMU_3    0x113

#define CAN2_ID_GPS_0    0x120
#define CAN2_ID_GPS_1    0x121
#define CAN2_ID_GPS_2    0x122
#define CAN2_ID_GPS_3    0x123
#define CAN2_ID_GPS_4    0x124

#define CAN2_ID_EKF_0    0x210
#define CAN2_ID_EKF_1    0x211

#define CAN2_ID_EKF_2    0x212
#define CAN2_ID_EKF_3    0x213
#define CAN2_ID_EKF_4    0x214
#define CAN2_ID_EKF_5    0x215

#define CAN2_EKF_FRAME_COUNT  6

#endif
