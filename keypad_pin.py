import time
from pad4pi import rpi_gpio
import RPi.GPIO as GPIO

# Define 4x4 keypad layout
KEYPAD = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"]
]

# Define GPIO pins for rows and columns
ROW_PINS = [5, 6, 13, 19]
COL_PINS = [12, 16, 20, 21]

factory = rpi_gpio.KeypadFactory()
keypad = factory.create_keypad(keypad=KEYPAD, row_pins=ROW_PINS, col_pins=COL_PINS)

entered_pin = []

def read_stored_pin():
    try:
        with open("pin.txt", "r") as f:
            return f.read().strip()
    except FileNotFoundError:
        return "1234"

def handle_key(key):
    global entered_pin
    if key == "#":
        pin_code = "".join(entered_pin)
        stored_pin = read_stored_pin()
        if pin_code == stored_pin:
            print("[✓] Access Granted!")
            GPIO.output(18, GPIO.HIGH)
            time.sleep(5)
            GPIO.output(18, GPIO.LOW)
        else:
            print("[✗] Access Denied!")
        entered_pin = []
    elif key == "*":
        print("[•] PIN Cleared")
        entered_pin = []
    else:
        entered_pin.append(key)
        print("Pressed:", key)

# Setup relay pin
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup(18, GPIO.OUT)
GPIO.output(18, GPIO.LOW)

# Register keypad press handler
keypad.registerKeyPressHandler(handle_key)

try:
    print("[*] Keypad ready. Enter PIN followed by #:")
    while True:
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\n[!] Exiting...")
finally:
    GPIO.cleanup()