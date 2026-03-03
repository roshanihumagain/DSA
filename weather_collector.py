import threading
import time
from queue import Queue

import requests
import tkinter as tk
from tkinter import ttk, messagebox

import matplotlib

# Use TkAgg backend so matplotlib works nicely with Tkinter
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt


# Replace this with your actual OpenWeatherMap API key.
# The program assumes a valid key to get real data.
API_KEY = "46f7bc6d15c65e064fb9b1a0a2d83d76"

# Cities to query
CITIES = [
    "Kathmandu",
    "Pokhara",
    "Biratnagar",
    "Nepalgunj",
    "Dhangadhi",
]


def build_weather_url(city_name: str) -> str:
    """Construct the OpenWeatherMap API URL for a given city."""
    return (
        "https://api.openweathermap.org/data/2.5/weather"
        f"?q={city_name}&appid={API_KEY}&units=metric"
    )


def fetch_weather_for_city(city_name: str):
    """
    Fetch weather for a single city.

    Returns a dict with fields:
        city, temp, humidity, pressure

    If the API call fails, we return 'N/A' values so the UI still works.
    """
    url = build_weather_url(city_name)
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        main = data.get("main", {})
        temp = main.get("temp", "N/A")
        humidity = main.get("humidity", "N/A")
        pressure = main.get("pressure", "N/A")
    except Exception:
        temp = "N/A"
        humidity = "N/A"
        pressure = "N/A"

    return {
        "city": city_name,
        "temp": temp,
        "humidity": humidity,
        "pressure": pressure,
    }


def sequential_fetch(cities):
    """
    Sequentially fetch weather for each city.

    - We call the API one city after another.
    - Total time is roughly the sum of all individual response times.
    - Time complexity is O(n) for n cities, but each call waits
      for the previous one to finish, so latency scales linearly.
    """
    results = []
    start = time.perf_counter()
    for city in cities:
        results.append(fetch_weather_for_city(city))
    end = time.perf_counter()
    elapsed = end - start
    return results, elapsed


def worker_thread(city_name: str, q: Queue):
    """
    Worker function for each thread.

    - Fetches weather for a single city.
    - Puts the result into the shared Queue.
    - Does NOT touch any Tkinter widgets (Tk is not thread-safe).
    """
    result = fetch_weather_for_city(city_name)
    q.put(result)


def parallel_fetch(cities):
    """
    Multi-threaded weather fetch.

    - We start one thread per city.
    - Each thread performs the network request independently.
    - A Queue is used for thread-safe result collection.
    - We join all threads and then read all results from the Queue.

    Why this improves performance:
    - Network requests are I/O-bound (they spend most time waiting).
    - Python threads can overlap this waiting time.
    - Instead of waiting for each request to finish before starting
      the next one (sequential), we start them all and wait once.
    - Time complexity with respect to number of cities is still O(n),
      but overall latency is closer to the *maximum* single-city
      response time instead of the *sum* of all response times.
    """
    q: Queue = Queue()
    threads = []

    start = time.perf_counter()
    for city in cities:
        t = threading.Thread(target=worker_thread, args=(city, q), daemon=True)
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    results = []
    while not q.empty():
        results.append(q.get())

    end = time.perf_counter()
    elapsed = end - start

    # Preserve original city order in the results
    ordered = []
    by_city = {item["city"]: item for item in results}
    for city in cities:
        if city in by_city:
            ordered.append(by_city[city])

    return ordered, elapsed


def update_table(tree: ttk.Treeview, results):
    """Update the Treeview with new weather data (main thread only)."""
    # Clear previous rows
    for item in tree.get_children():
        tree.delete(item)

    # Insert new rows
    for row in results:
        tree.insert(
            "",
            tk.END,
            values=(
                row["city"],
                row["temp"],
                row["humidity"],
                row["pressure"],
            ),
        )


def show_latency_label(label_widget: ttk.Label, seq_time: float, par_time: float):
    """Display latency comparison text in the label."""
    text = (
        f"Sequential time: {seq_time:.3f} s    "
        f"Parallel time: {par_time:.3f} s"
    )
    label_widget.config(text=text)


def show_latency_chart(seq_time: float, par_time: float):
    """
    Show a bar chart comparing sequential and parallel execution times.

    This must be called from the main thread (Tkinter + matplotlib).
    """
    labels = ["Sequential", "Parallel"]
    times = [seq_time, par_time]
    colors = ["tab:blue", "tab:green"]

    plt.figure(figsize=(5, 4))
    plt.bar(labels, times, color=colors)
    plt.ylabel("Time (seconds)")
    plt.title("Weather Fetch: Sequential vs Parallel")
    for i, t in enumerate(times):
        plt.text(i, t, f"{t:.3f}s", ha="center", va="bottom")
    plt.tight_layout()
    plt.show()


def run_benchmark_and_update_ui(root, tree, latency_label, fetch_button):
    """
    Run both sequential and parallel fetches in a background thread,
    then update the UI safely using root.after().

    Important note:
    - Tkinter widgets must only be accessed from the main thread.
      Accessing them from worker threads can cause random crashes
      and UI corruption because Tk is not thread-safe. Therefore,
      this function performs network work and timing in a background
      thread, but all UI updates are scheduled back on the main
      thread using root.after().
    """

    def worker():
        # Disable the button in the main thread before long work starts
        root.after(0, lambda: fetch_button.config(state=tk.DISABLED))

        # Run sequential and parallel fetches (timing comparison)
        seq_results, seq_time = sequential_fetch(CITIES)
        par_results, par_time = parallel_fetch(CITIES)

        def apply_updates():
            # Update table with parallel results as required
            update_table(tree, par_results)
            # Show latency comparison
            show_latency_label(latency_label, seq_time, par_time)
            # Show the bar chart
            show_latency_chart(seq_time, par_time)
            # Re-enable the button
            fetch_button.config(state=tk.NORMAL)

        # Schedule all UI updates on the main thread
        root.after(0, apply_updates)

    threading.Thread(target=worker, daemon=True).start()


def on_fetch_weather(root, tree, latency_label, fetch_button):
    """
    Callback for "Fetch Weather" button.

    - Runs sequential + parallel benchmark in a background thread.
    - Keeps GUI responsive because mainloop is never blocked.
    """
    if API_KEY == "YOUR_API_KEY":
        messagebox.showwarning(
            "API Key Missing",
            "Please replace API_KEY with your actual OpenWeatherMap API key "
            "at the top of the script.",
        )
        return

    run_benchmark_and_update_ui(root, tree, latency_label, fetch_button)


def create_main_window():
    """Set up the Tkinter GUI."""
    root = tk.Tk()
    root.title("Multi-threaded Weather Data Collector")
    root.geometry("700x400")

    main_frame = ttk.Frame(root, padding=10)
    main_frame.pack(fill=tk.BOTH, expand=True)

    # Treeview for weather table
    columns = ("city", "temp", "humidity", "pressure")
    tree = ttk.Treeview(main_frame, columns=columns, show="headings", height=8)
    tree.heading("city", text="City")
    tree.heading("temp", text="Temperature (°C)")
    tree.heading("humidity", text="Humidity (%)")
    tree.heading("pressure", text="Pressure (hPa)")

    tree.column("city", width=120, anchor="center")
    tree.column("temp", width=130, anchor="center")
    tree.column("humidity", width=110, anchor="center")
    tree.column("pressure", width=120, anchor="center")

    tree.pack(fill=tk.X, padx=5, pady=5)

    # Latency label
    latency_label = ttk.Label(main_frame, text="Sequential time: --    Parallel time: --")
    latency_label.pack(pady=10)

    # Fetch button
    fetch_button = ttk.Button(
        main_frame,
        text="Fetch Weather",
        command=lambda: on_fetch_weather(root, tree, latency_label, fetch_button),
    )
    fetch_button.pack(pady=5)

    # Note: complexity explanation
    # - Both sequential and parallel versions perform O(n) total work
    #   for n cities, since each city requires one API call.
    # - The *latency* differs:
    #     * Sequential ~ n * T (sum of all city response times).
    #     * Parallel  ~ max(T_i) (dominant single request time),
    #       plus small overhead for threading.
    # - For I/O-bound tasks like network requests, threads help overlap
    #   waiting times, significantly reducing the wall-clock time.

    return root


if __name__ == "__main__":
    root = create_main_window()
    root.mainloop()

