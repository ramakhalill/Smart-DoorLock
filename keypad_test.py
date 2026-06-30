from pad4pi import rpi_gpio
import time

# Keypad layout
KEYPAD = [
    ["1", "2", "3", "A"],
    ["4", "5", "6", "B"],
    ["7", "8", "9", "C"],
    ["*", "0", "#", "D"]
]

# Safe GPIO pins (BCM mode)
ROW_PINS = [5, 6, 13, 19]     # Connect to R1, R2, R3, R4
COL_PINS = [12, 16, 20, 21]   # Connect to C1, C2, C3, C4

# Set up keypad
factory = rpi_gpio.KeypadFactory()
keypad = factory.create_keypad(keypad=KEYPAD, row_pins=ROW_PINS, col_pins=COL_PINS)

def print_key(key):
    print(f"Key Pressed: {key}")

# Register the key press handler
keypad.registerKeyPressHandler(print_key)

print("Press keys on the keypad. Ctrl+C to exit.")

try:
    while True:
        time.sleep(0.1)  # Sleep to reduce CPU usage
except KeyboardInterrupt:
    print("\nStopped by user")
finally:
    import RPi.GPIO as GPIO
    GPIO.cleanup()