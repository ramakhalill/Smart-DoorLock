from pyfingerprint.pyfingerprint import PyFingerprint
import sqlite3
import time

# Connect to sensor
try:
    f = PyFingerprint('/dev/ttyUSB0', 57600, 0xFFFFFFFF, 0x00000000)

    if not f.verifyPassword():
        raise ValueError('Fingerprint sensor password is wrong!')

except Exception as e:
    print('Failed to initialize sensor:', str(e))
    exit(1)

print('Currently used templates:', f.getTemplateCount())

# Enroll fingerprint
def enroll_finger():
    print('Waiting for finger...')
    while not f.readImage():
        pass

    f.convertImage(0x01)

    result = f.searchTemplate()
    positionNumber = result[0]

    if positionNumber >= 0:
        print('Finger already exists at position', positionNumber)
        return

    print('Remove finger...')
    time.sleep(2)

    print('Place the same finger again...')
    while not f.readImage():
        pass

    f.convertImage(0x02)

    if f.compareCharacteristics() == 0:
        raise Exception('Fingers do not match')

    f.createTemplate()
    position = f.storeTemplate()
    print('Finger enrolled at position:', position)

# Search fingerprint
def search_finger():
    print('Waiting for finger...')
    while not f.readImage():
        pass

    f.convertImage(0x01)
    result = f.searchTemplate()
    positionNumber = result[0]
    accuracyScore = result[1]

    if positionNumber == -1:
        print('No match found')
    else:
        print(f'Match found at position {positionNumber} with accuracy {accuracyScore}')

# Delete fingerprint
def delete_fingerprint():
    try:
        position = int(input("Enter the template position to delete (0 - 999): "))
        if f.deleteTemplate(position):
            print(f"Successfully deleted fingerprint at position {position}")
        else:
            print("Failed to delete fingerprint.")
    except Exception as e:
        print("Error deleting fingerprint:", str(e))

# Menu
while True:
    print("\n--- Fingerprint System Menu ---")
    choice = input("1. Enroll\n2. Search\n3. Exit\n4. Delete\nChoose: ")
    
    if choice == '1':
        enroll_finger()
    elif choice == '2':
        search_finger()
    elif choice == '3':
        break
    elif choice == '4':
        delete_fingerprint()
    else:
        print("Invalid choice. Please select 1, 2, 3, or 4.")
