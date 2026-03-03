import itertools
import tkinter as tk
from tkinter import ttk


# Fixed dataset – used exactly as provided
tourist_spots = [
    {"name": "Pashupatinath Temple", "lat": 27.7104, "lon": 85.3488,
     "fee": 100, "open": 6, "close": 18, "tags": ["culture", "religious"]},

    {"name": "Swayambhunath Stupa", "lat": 27.7149, "lon": 85.2906,
     "fee": 200, "open": 7, "close": 17, "tags": ["culture", "heritage"]},

    {"name": "Garden of Dreams", "lat": 27.7125, "lon": 85.3170,
     "fee": 150, "open": 9, "close": 21, "tags": ["nature", "relaxation"]},

    {"name": "Chandragiri Hills", "lat": 27.6616, "lon": 85.2458,
     "fee": 700, "open": 9, "close": 17, "tags": ["nature", "adventure"]},

    {"name": "Kathmandu Durbar Square", "lat": 27.7048, "lon": 85.3076,
     "fee": 100, "open": 10, "close": 17, "tags": ["culture", "heritage"]}
]


def parse_interests(raw: str):
    """Convert comma-separated interests to a cleaned lowercase set."""
    if not raw.strip():
        return set()
    return {part.strip().lower() for part in raw.split(",") if part.strip()}


def tag_match_count(spot, interests):
    """Count how many of the user's interests match this spot's tags."""
    if not interests:
        return 0
    return sum(1 for t in spot["tags"] if t.lower() in interests)


def greedy_itinerary(max_time_hours, max_budget, interests):
    """
    Heuristic greedy itinerary planner.

    Heuristic idea:
    - Assign each spot a score based on:
          score = tag_match / (fee + 1)
      so that:
      * More matching tags increases the score (better interest fit)
      * Higher fee decreases the score (penalizes expensive spots)
    - Sort all spots in descending order by this score.
    - Iteratively add spots in that order as long as:
        * total_time + 2 hours per visit <= max_time
        * total_cost + fee <= max_budget

    Complexity:
    - We compute the score for each of n spots: O(n)
    - Sort them: O(n log n)
    - Single linear pass to choose spots: O(n)
    - Overall time complexity: O(n log n) with very small constant factors.
    """
    interests_set = parse_interests(interests)

    # Compute heuristic score for each spot
    scored_spots = []
    for spot in tourist_spots:
        matches = tag_match_count(spot, interests_set)
        score = matches / (spot["fee"] + 1)
        scored_spots.append((score, spot, matches))

    # Sort by score descending (best first)
    scored_spots.sort(key=lambda x: x[0], reverse=True)

    selected = []
    total_time = 0
    total_cost = 0
    visit_time = 2  # each visit = 2 hours

    for score, spot, matches in scored_spots:
        if total_time + visit_time > max_time_hours:
            continue
        if total_cost + spot["fee"] > max_budget:
            continue

        selected.append(spot)
        total_time += visit_time
        total_cost += spot["fee"]

    return selected, total_time, total_cost


def brute_force_best_count(max_time_hours, max_budget):
    """
    Brute force comparison using permutations.

    Goal:
    - Explore all possible visiting orders and find the one that
      visits the maximum number of spots while respecting:
        * total_time <= max_time_hours (2 hours per spot)
        * total_cost <= max_budget
    - We only compare "number of spots visited", not score.

    Logic:
    - For k from n down to 1:
        * Generate all permutations of size k.
        * For each permutation, simulate sequentially adding spots
          (each adding 2 hours and its fee). If the cumulative
          time or budget is exceeded, stop that permutation early.
        * If a full permutation of size k fits constraints,
          we can immediately return it, because we are checking
          from the largest k downwards.

    Complexity:
    - There are n spots. In the worst case we enumerate:
         sum_{k=1}^{n} P(n, k) permutations
      where P(n, k) = n! / (n-k)!.
    - This is on the order of O(n!):
        * factorial growth is extremely fast.
        * For n = 5 (our dataset), this is manageable.
        * For large n, this is completely infeasible.
    - This illustrates the huge complexity gap compared to
      the greedy heuristic which is only O(n log n).
    """
    n = len(tourist_spots)
    visit_time = 2

    # Try longer itineraries first; first feasible one is optimal in count
    for k in range(n, 0, -1):
        for perm in itertools.permutations(tourist_spots, k):
            total_time = 0
            total_cost = 0
            valid = True

            for spot in perm:
                if total_time + visit_time > max_time_hours:
                    valid = False
                    break
                if total_cost + spot["fee"] > max_budget:
                    valid = False
                    break
                total_time += visit_time
                total_cost += spot["fee"]

            if valid:
                return list(perm), total_time, total_cost

    # If nothing fits (e.g., budget extremely low), return empty itinerary
    return [], 0, 0


def format_itinerary_result(title, spots, total_time, total_cost):
    """Pretty-print an itinerary result for display in the text box."""
    lines = [title, "-" * len(title)]
    if not spots:
        lines.append("No spots can be visited under the given constraints.")
    else:
        for idx, spot in enumerate(spots, start=1):
            tags = ", ".join(spot["tags"])
            lines.append(f"{idx}. {spot['name']} (Fee: {spot['fee']}, Tags: {tags})")

        lines.append("")
        lines.append(f"Total spots: {len(spots)}")
        lines.append(f"Total time: {total_time} hours")
        lines.append(f"Total cost: {total_cost}")

    return "\n".join(lines)


def on_generate_plan(time_var, budget_var, interests_var, output_widget):
    """Handle 'Generate Plan' button: run greedy heuristic and show result."""
    try:
        max_time = float(time_var.get())
        max_budget = float(budget_var.get())
    except ValueError:
        output_widget.delete("1.0", tk.END)
        output_widget.insert(tk.END, "Please enter valid numeric values for time and budget.\n")
        return

    interests = interests_var.get()
    spots, total_time, total_cost = greedy_itinerary(max_time, max_budget, interests)

    result_text = format_itinerary_result(
        "Heuristic Greedy Itinerary",
        spots,
        total_time,
        total_cost,
    )

    output_widget.delete("1.0", tk.END)
    output_widget.insert(tk.END, result_text)


def on_compare_brute_force(time_var, budget_var, interests_var, output_widget):
    """Handle 'Compare with Brute Force' button: run brute force and show result."""
    try:
        max_time = float(time_var.get())
        max_budget = float(budget_var.get())
    except ValueError:
        output_widget.delete("1.0", tk.END)
        output_widget.insert(tk.END, "Please enter valid numeric values for time and budget.\n")
        return

    # Interests are not used in brute-force comparison (only count matters),
    # but we read them for completeness and potential extension.
    _ = interests_var.get()

    spots, total_time, total_cost = brute_force_best_count(max_time, max_budget)

    result_text = format_itinerary_result(
        "Brute Force Optimal (by Count)",
        spots,
        total_time,
        total_cost,
    )

    output_widget.delete("1.0", tk.END)
    output_widget.insert(tk.END, result_text)


def create_main_window():
    """Create and configure the main Tkinter window and widgets."""
    root = tk.Tk()
    root.title("Tourist Spot Optimizer")

    main_frame = ttk.Frame(root, padding=10)
    main_frame.grid(row=0, column=0, sticky="nsew")

    root.rowconfigure(0, weight=1)
    root.columnconfigure(0, weight=1)

    # Input variables
    time_var = tk.StringVar()
    budget_var = tk.StringVar()
    interests_var = tk.StringVar()

    # Layout: labels and entries
    ttk.Label(main_frame, text="Total Time (hours):").grid(row=0, column=0, sticky="w", padx=5, pady=5)
    time_entry = ttk.Entry(main_frame, textvariable=time_var, width=20)
    time_entry.grid(row=0, column=1, sticky="w", padx=5, pady=5)

    ttk.Label(main_frame, text="Maximum Budget:").grid(row=1, column=0, sticky="w", padx=5, pady=5)
    budget_entry = ttk.Entry(main_frame, textvariable=budget_var, width=20)
    budget_entry.grid(row=1, column=1, sticky="w", padx=5, pady=5)

    ttk.Label(main_frame, text="Interests (comma separated):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
    interests_entry = ttk.Entry(main_frame, textvariable=interests_var, width=40)
    interests_entry.grid(row=2, column=1, sticky="w", padx=5, pady=5)

    # Buttons
    btn_frame = ttk.Frame(main_frame)
    btn_frame.grid(row=3, column=0, columnspan=2, sticky="w", pady=(10, 5))

    generate_btn = ttk.Button(
        btn_frame,
        text="Generate Plan",
        command=lambda: on_generate_plan(time_var, budget_var, interests_var, output_text),
    )
    generate_btn.grid(row=0, column=0, padx=5)

    compare_btn = ttk.Button(
        btn_frame,
        text="Compare with Brute Force",
        command=lambda: on_compare_brute_force(time_var, budget_var, interests_var, output_text),
    )
    compare_btn.grid(row=0, column=1, padx=5)

    # Output text box
    output_text = tk.Text(main_frame, width=70, height=18, wrap="word")
    output_text.grid(row=4, column=0, columnspan=2, sticky="nsew", pady=(10, 0))

    # Scrollbar for text box
    scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=output_text.yview)
    scrollbar.grid(row=4, column=2, sticky="ns")
    output_text.configure(yscrollcommand=scrollbar.set)

    # Configure grid expansion
    main_frame.rowconfigure(4, weight=1)
    main_frame.columnconfigure(1, weight=1)

    # Set some default values for easier testing
    time_var.set("8")
    budget_var.set("1000")
    interests_var.set("culture, nature")

    return root


if __name__ == "__main__":
    root = create_main_window()
    root.mainloop()

