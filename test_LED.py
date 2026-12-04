import sys, time, ctypes, usb1

if len(sys.argv) < 3:
    print("Usage: termux-usb -r -e 'python send_test.py ON [115200|9600]' /dev/bus/usb/XXX/YYY")
    sys.exit(1)

cmd = sys.argv[1].strip() + "\n"
baud = int(sys.argv[2]) if len(sys.argv) >= 4 else 115200
fd = int(sys.argv[-1])  # termux-usb always puts fd as the last argument

ctypes.CDLL('libusb-1.0.so').libusb_set_option(None, 2)
ctx = usb1.USBContext()
handle = ctx.wrapSysDevice(fd)
dev = handle.getDevice()
vid, pid = dev.getVendorID(), dev.getProductID()

iface_num, ep_in, ep_out = 0, 0x82, 0x02
for iface in dev[0]:
    for setting in iface:
        ins = [e.getAddress() for e in setting if (e.getAddress() & 0x80) and (e.getAttributes() & 3) == 2]
        outs = [e.getAddress() for e in setting if not (e.getAddress() & 0x80) and (e.getAttributes() & 3) == 2]
        if ins and outs:
            iface_num, ep_in, ep_out = setting.getNumber(), ins[0], outs[0]
            break

handle.claimInterface(iface_num)

if vid == 0x10C4:    # CP2102
    handle.controlWrite(0x41, 0x00, 0x0001, iface_num, b'')
    handle.controlWrite(0x41, 0x1E, 0, iface_num, baud.to_bytes(4, 'little'))
    handle.controlWrite(0x41, 0x07, 0x0303, iface_num, b'')
elif vid == 0x1A86:  # Complete CH340 / CH9102 init sequence
    handle.controlWrite(0x40, 0xA1, 0, 0, b'')
    handle.controlWrite(0x40, 0x9A, 0x2518, 0x0050, b'')  # Enable TX/RX + 8N1
    handle.controlWrite(0x40, 0xA1, 0x501F, 0xD90A, b'')  # Reset UART
    if baud == 9600:
        handle.controlWrite(0x40, 0x9A, 0x1312, 0xB202, b'')  # 9600 baud divisor
        handle.controlWrite(0x40, 0x9A, 0x0F2C, 0x0008, b'')
    else:  # 115200 baud
        handle.controlWrite(0x40, 0x9A, 0x1312, 0xCC03, b'')  # 115200 baud divisor
        handle.controlWrite(0x40, 0x9A, 0x0F2C, 0x0008, b'')
    handle.controlWrite(0x40, 0xA4, 0xFF, 0, b'')            # Release DTR/RTS so ESP32 runs normally

time.sleep(2.0)

# Flush any startup text
while True:
    try:
        data = handle.bulkRead(ep_in, 512, timeout=50)
        if data:
            txt = bytes(data).decode('utf-8', errors='ignore').strip()
            if txt:
                print("Boot:", txt)
    except Exception:
        break

# Send command
handle.bulkWrite(ep_out, cmd.encode('utf-8'))
print(f"Sent ({baud} baud): {cmd.strip()}")

# Read response
time.sleep(0.3)
for _ in range(5):
    try:
        reply = handle.bulkRead(ep_in, 256, timeout=200)
        if reply:
            print("ESP32 Text:", bytes(reply).decode('utf-8', errors='replace').strip())
            print("ESP32 Hex :", bytes(reply).hex())
    except Exception:
        pass