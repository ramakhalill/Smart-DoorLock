import RPi.GPIO as GPIO
import time

PIN = 5  # Try other row pins one at a time if needed

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup(PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

def on_press(channel):
    print(f"Edge detected on pin {channel}")

try:
    GPIO.add_event_detect(PIN, GPIO.FALLING, callback=on_press, bouncetime=200)
    print(f"Listening for falling edge on GPIO{PIN}... Press Ctrl+C to exit.")
    while True:
        time.sleep(1)

except RuntimeError as e:
    print("FAILED: ", e)
finally:
    GPIO.cleanup()