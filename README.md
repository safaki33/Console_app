# Zephyr RTOS - Console Application

A multi-threaded embedded application developed using Zephyr RTOS on the Nordic nRF52832 DK.

## Features
- LED thread running at 500 ms intervals
- Console thread running at 1000 ms intervals
- Independent thread stacks and control blocks
- CPU utilization and stack usage monitoring
- Real-time UART telemetry at 115200 baud
- Python-based live monitoring dashboard
- Kernel-level debugging with VS Code

## Hardware & Software
- Nordic nRF52 DK (PCA10040)
- Zephyr RTOS
- nRF Connect SDK
- C and Python

## Thread Configuration

| Thread | Priority | Stack Size | Interval |
|---|---:|---:|---:|
| LED | 7 | 1024 B | 500 ms |
| Console | 7 | 2048 B | 1000 ms |

## Run the Python Dashboard

```bash
pip install pyserial
python monitor.py
```

Select the appropriate COM port and connect at 115200 baud.
