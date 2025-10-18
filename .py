import serial
import time
import pytz
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
from datetime import datetime
import csv
import os

# === CONFIGURATION ===
SERIAL_PORT = "/dev/tty.usbmodem1101"   # Adjust if needed
BAUD_RATE = 115200
MAX_DATA_POINTS = 60
LOCATION = "I-House Berkeley, Dining Commons"
CSV_FILE = "temperature_log.csv"

# === TIMEZONE ===
berkeley_tz = pytz.timezone("America/Los_Angeles")

# === DATA STORAGE ===
temps = deque([0]*MAX_DATA_POINTS, maxlen=MAX_DATA_POINTS)
times = deque([0]*MAX_DATA_POINTS, maxlen=MAX_DATA_POINTS)

# === CSV INITIALIZATION ===
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, mode='w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Time (Berkeley)", "Temperature (°C)", "Status", "Location"])

# === PLOT SETUP ===
plt.style.use('dark_background')
fig, (ax, ax_text) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={'width_ratios': [3, 1]})
plt.subplots_adjust(wspace=0.35)

# Left: temperature graph
line, = ax.plot([], [], lw=2)
ax.set_ylim(0, 40)
ax.set_xlim(0, MAX_DATA_POINTS)
ax.set_xlabel("Time (s)")
ax.set_ylabel("Temperature °C")
ax.set_title("🌡️ Smart Temperature Monitor - Feather RP2040")

# Right: text display
ax_text.axis("off")

# Separate text objects for different parts
text_time = ax_text.text(0.05, 0.95, "", fontsize=12, color='white', verticalalignment='top', transform=ax_text.transAxes)
text_temp = ax_text.text(0.05, 0.75, "", fontsize=16, fontweight='bold', color='white', verticalalignment='top', transform=ax_text.transAxes)
text_status = ax_text.text(0.05, 0.55, "", fontsize=12, color='white', verticalalignment='top', transform=ax_text.transAxes)
text_advice = ax_text.text(0.05, 0.35, "", fontsize=12, color='white', verticalalignment='top', wrap=True, transform=ax_text.transAxes)
text_location = ax_text.text(0.05, 0.05, "", fontsize=10, color='white', verticalalignment='bottom', transform=ax_text.transAxes)

# === CONNECT TO FEATHER ===
ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
time.sleep(2)
print(f"✅ Connected to Feather on {SERIAL_PORT}")
print("Displaying real-time temperature dashboard with gradient background...\n")

# === COLOR HELPER ===
def get_temp_color(temp_c):
    if temp_c <= 15:
        return "deepskyblue", "#003366"  # temp color, background color
    elif temp_c <= 20:
        return "limegreen", "#004d00"
    elif temp_c <= 29:
        return "gold", "#994d00"
    else:
        return "red", "#660000"

# === UPDATE FUNCTION ===
def update(frame):
    try:
        line_str = ser.readline().decode("utf-8").strip()
        if "Temperature:" in line_str:
            temp_str = line_str.split("Temperature:")[1].split("°C")[0].strip()
            temp_c = float(temp_str)
            temps.append(temp_c)
            times.append(time.time())

            temp_color, bg_color = get_temp_color(temp_c)

            # Determine level & advice
            if temp_c <= 15:
                level = "❄️ LOW TEMP"
                message = "Bundle up! Stay warm indoors."
            elif temp_c <= 20:
                level = "🌿 COMFORTABLE"
                message = "Perfect conditions. Enjoy your day!"
            elif temp_c <= 29:
                level = "☀️ MODERATE HEAT"
                message = "Stay hydrated and take breaks."
            else:
                level = "🔥 EXTREME HEAT"
                message = "Avoid outdoor exposure!"

            # Update graph
            line.set_data(range(len(temps)), temps)
            line.set_color(temp_color)
            ax.set_ylim(min(temps) - 2, max(temps) + 2)
            ax.set_facecolor("black")

            # Current Berkeley time
            current_time = datetime.now(berkeley_tz).strftime("%Y-%m-%d %H:%M:%S")

            # Dynamically increase temperature number size for visibility
            if temp_c > 29:
                temp_fontsize = 22
            elif temp_c > 20:
                temp_fontsize = 20
            else:
                temp_fontsize = 16

            # Update text objects
            text_time.set_text(f"🕒 Time (Berkeley): {current_time}")
            text_temp.set_text(f"🌡️ Temperature: {temp_c:.2f}°C")
            text_temp.set_color(temp_color)        # Only temp number changes color
            text_temp.set_fontsize(temp_fontsize) # Dynamic font size
            text_status.set_text(f"📊 Status: {level}")
            text_advice.set_text(f"💡 Advice: {message}")
            text_location.set_text(f"📍 Location: {LOCATION}")

            ax_text.set_facecolor(bg_color)

            # Console output
            print(f"{current_time} | {temp_c:.2f}°C | {level}")

            # Save to CSV
            with open(CSV_FILE, mode='a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow([current_time, f"{temp_c:.2f}", level, LOCATION])

    except Exception as e:
        print("⚠️ Error reading serial data:", e)

# === ANIMATION ===
ani = animation.FuncAnimation(fig, update, interval=1000)
plt.show()
