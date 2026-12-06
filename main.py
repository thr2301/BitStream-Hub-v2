import machine
import utime
import math
import ssd1306

I2C_SDA_PIN = 0
I2C_SCL_PIN = 1
DISPLAY_WIDTH = 128
DISPLAY_HEIGHT = 64
DISPLAY_COLUMNS = DISPLAY_WIDTH // 8
DISPLAY_ROWS = DISPLAY_HEIGHT // 8

i2c = machine.I2C(
    0,
    sda=machine.Pin(I2C_SDA_PIN),
    scl=machine.Pin(I2C_SCL_PIN),
    freq=400000,
)
oled_addresses = i2c.scan()
oled_address = next((address for address in (0x3C, 0x3D) if address in oled_addresses), None)
if oled_address is None:
    raise OSError("OLED not found at I2C address 0x3C or 0x3D")

oled = ssd1306.SSD1306_I2C(
    DISPLAY_WIDTH, DISPLAY_HEIGHT, i2c, addr=oled_address
)


def fill_polygon(points):
    min_y = min(point[1] for point in points)
    max_y = max(point[1] for point in points)
    for y in range(min_y, max_y + 1):
        intersections = []
        for index in range(len(points)):
            x1, y1 = points[index]
            x2, y2 = points[(index + 1) % len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                intersections.append(
                    int(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
                )
        intersections.sort()
        for index in range(0, len(intersections), 2):
            start = intersections[index]
            end = intersections[index + 1]
            oled.hline(start, y, end - start + 1, 1)


def show_logo():
    oled.fill(0)
    oled.fill_rect(23, 0, 61, 10, 1)
    oled.fill_rect(48, 10, 12, 54, 1)
    oled.fill_rect(68, 10, 10, 54, 1)
    fill_polygon((
        (78, 10),
        (99, 21),
        (99, 27),
        (89, 36),
        (99, 46),
        (99, 55),
        (104, 64),
        (89, 64),
        (89, 46),
        (78, 41),
        (78, 31),
        (89, 31),
        (89, 22),
    ))
    oled.show()


show_logo()
utime.sleep_ms(2000)
display_lines = []


def log(*values):
    message = " ".join(str(value) for value in values)
    print(message)

    if not message:
        display_lines.append("")
    else:
        for start in range(0, len(message), DISPLAY_COLUMNS):
            display_lines.append(message[start:start + DISPLAY_COLUMNS])

    while len(display_lines) > DISPLAY_ROWS:
        del display_lines[0]

    oled.fill(0)
    for row, line in enumerate(display_lines):
        oled.text(line, 0, row * 8)
    oled.show()

select_button = machine.Pin(14, machine.Pin.IN, machine.Pin.PULL_UP)
confirm_button = machine.Pin(18, machine.Pin.IN, machine.Pin.PULL_UP)

log("Waiting for Confirm")
while True:
    if confirm_button.value() == 0:
        utime.sleep_ms(30)
        if confirm_button.value() == 0:
            while confirm_button.value() == 0:
                utime.sleep_ms(10)
            utime.sleep_ms(30)
            break
    utime.sleep_ms(10)

log("=== Beatstream Hub ===")
log("Initializing sensors...")

sig_pin = machine.Pin(15)
led = machine.Pin(16, machine.Pin.OUT)
led2 = machine.Pin(17, machine.Pin.OUT)
led3 = machine.Pin(13, machine.Pin.OUT)
adc = machine.ADC(26)
conversion_factor = 3.3 / 65535

led.value(1)
led2.value(1)
led3.value(0)
log("Sensors initialized")
log("Buttons ready: Select = cycle action, Confirm = activate action")


def check_for_button():
    buttons = (
        ("select", select_button),
        ("confirm", confirm_button),
    )
    for choice, button in buttons:
        if button.value() == 0:
            utime.sleep_ms(30)
            if button.value() == 0:
                while button.value() == 0:
                    utime.sleep_ms(10)
                utime.sleep_ms(30)
                return choice
    return None


def wait_for_button():
    while True:
        button = check_for_button()
        if button is not None:
            return button
        utime.sleep_ms(10)


def get_distance():
    sig_pin.init(machine.Pin.OUT)
    sig_pin.value(0)
    utime.sleep_us(2)
    sig_pin.value(1)
    utime.sleep_us(10)
    sig_pin.value(0)
    sig_pin.init(machine.Pin.IN)

    start_time = utime.ticks_us()
    while sig_pin.value() == 0:
        if utime.ticks_diff(utime.ticks_us(), start_time) > 20000:
            return None

    pulse_start = utime.ticks_us()
    while sig_pin.value() == 1:
        if utime.ticks_diff(utime.ticks_us(), pulse_start) > 20000:
            return None

    pulse_end = utime.ticks_us()
    return (utime.ticks_diff(pulse_end, pulse_start) * 0.0343) / 2


def get_sound_data():
    samples = 250
    sample_delay = 50
    sample_buffer = []
    start_time = utime.ticks_us()

    for _ in range(samples):
        sample_buffer.append(adc.read_u16())
        utime.sleep_us(sample_delay)

    end_time = utime.ticks_us()
    max_raw = max(sample_buffer)
    avg_raw = sum(sample_buffer) / samples
    voltage = max_raw * conversion_factor
    db = 20 * math.log10((voltage if voltage > 0 else 0.0001) / 0.006)

    crossings = 0
    for i in range(1, len(sample_buffer)):
        previous = sample_buffer[i - 1]
        current = sample_buffer[i]
        if (previous < avg_raw and current >= avg_raw) or (
            previous > avg_raw and current <= avg_raw
        ):
            crossings += 1

    elapsed = utime.ticks_diff(end_time, start_time) / 1000000
    frequency = (crossings / 2) / elapsed
    return db, frequency


actions = ("distance", "sound", "quit")
action_labels = ("Distance", "Sound", "Quit")
selected_index = 0
active_sensor = None
quit_pending = False
restart_pending = False


def show_selection_menu():
    display_lines[:] = []
    log("Select mode :")
    for index, label in enumerate(action_labels):
        marker = " <-" if index == selected_index else ""
        log("{}. {}{}".format(index + 1, label, marker))


show_selection_menu()

while True:
    button = wait_for_button() if active_sensor is None else check_for_button()

    if restart_pending:
        if button == "select":
            restart_pending = False
            selected_index = 0
            led.value(1)
            led2.value(1)
            led3.value(0)
            log("Program ready.")
            show_selection_menu()
        elif button == "confirm":
            log("Software halted. Power remains on.")
            while True:
                utime.sleep_ms(1000)
        continue
    elif quit_pending:
        if button == "select":
            quit_pending = False
            selected_index = 0
            led.value(1)
            led2.value(1)
            led3.value(0)
            show_selection_menu()
        elif button == "confirm":
            log("Program stopped.")
            log("Select: restart")
            log("Confirm: power off")
            led.value(0)
            led2.value(0)
            led3.value(0)
            quit_pending = False
            restart_pending = True
        continue
    elif button == "confirm" and active_sensor is not None:
        log("Sensor data stopped. Select an action and press Confirm to resume.")
        active_sensor = None
        led.value(1)
        led2.value(1)
        show_selection_menu()
        continue
    elif button == "select":
        selected_index = (selected_index + 1) % len(actions)
        selected_action = actions[selected_index]
        show_selection_menu()
    elif button == "confirm":
        selected_action = actions[selected_index]
        if selected_action == "quit":
            log("Quit selected.")
            log("Select: go back")
            log("Confirm: stop")
            led.value(0)
            led2.value(0)
            led3.value(1)
            quit_pending = True
            continue
        active_sensor = selected_action
        if active_sensor == "distance":
            led.value(0)
            led2.value(1)
        else:
            led.value(1)
            led2.value(0)
        log("{} sensor active.".format(action_labels[selected_index]))

    if active_sensor is None:
        utime.sleep_ms(10)
        continue

    if active_sensor == "distance":
        distance = get_distance()
        if distance is None:
            log("No distance reading (measurement timed out). Check the sensor and wiring.")
        else:
            log("Distance: {} cm".format(round(distance, 2)))
    elif active_sensor == "sound":
        db, frequency = get_sound_data()
        log("Sound: {} dB, frequency: {} Hz".format(
            round(db, 2), round(frequency, 2)
        ))

    utime.sleep_ms(100)
