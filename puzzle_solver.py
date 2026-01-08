from collections import deque
import heapq
import time
import tkinter as tk
from tkinter import messagebox
import random

# =========================
# PUZZLE LOGIC
# =========================
GOAL_STATE = (1, 2, 3,
              4, 5, 6,
              7, 8, 0)

MOVES = {
    "UP": -3,
    "DOWN": 3,
    "LEFT": -1,
    "RIGHT": 1
}

# =========================
# UTILITY FUNCTIONS
# =========================
def get_blank_index(state):
    return state.index(0)

def is_valid_move(blank, move):
    if move == "LEFT" and blank % 3 == 0:
        return False
    if move == "RIGHT" and blank % 3 == 2:
        return False
    if move == "UP" and blank < 3:
        return False
    if move == "DOWN" and blank > 5:
        return False
    return True

def generate_children(state):
    children = []
    blank = get_blank_index(state)
    for move, shift in MOVES.items():
        if is_valid_move(blank, move):
            new_blank = blank + shift
            lst = list(state)
            lst[blank], lst[new_blank] = lst[new_blank], lst[blank]
            children.append((tuple(lst), move))
    return children

# =========================
# RANDOM SOLVABLE PUZZLE GENERATOR
# =========================
def generate_random_state(moves=30):
    state = GOAL_STATE
    for _ in range(moves):
        blank = get_blank_index(state)
        possible_moves = [m for m in MOVES if is_valid_move(blank, m)]
        move = random.choice(possible_moves)
        new_blank = blank + MOVES[move]
        lst = list(state)
        lst[blank], lst[new_blank] = lst[new_blank], lst[blank]
        state = tuple(lst)
    return state

# =========================
# BFS
# =========================
def bfs(start):
    start_time = time.time()
    queue = deque([(start, [])])
    visited = set([start])
    while queue:
        state, path = queue.popleft()
        if state == GOAL_STATE:
            return path, time.time() - start_time
        for child, move in generate_children(state):
            if child not in visited:
                visited.add(child)
                queue.append((child, path + [move]))
    return None, None

# =========================
# A*
# =========================
def manhattan_distance(state):
    distance = 0
    for i, tile in enumerate(state):
        if tile == 0:
            continue
        goal_pos = GOAL_STATE.index(tile)
        distance += abs(i // 3 - goal_pos // 3) + abs(i % 3 - goal_pos % 3)
    return distance

def a_star(start):
    start_time = time.time()
    heap = []
    heapq.heappush(heap, (manhattan_distance(start), 0, start, []))
    visited = set()
    while heap:
        f, g, state, path = heapq.heappop(heap)
        if state == GOAL_STATE:
            return path, time.time() - start_time
        if state in visited:
            continue
        visited.add(state)
        for child, move in generate_children(state):
            if child not in visited:
                heapq.heappush(heap, (g + 1 + manhattan_distance(child), g + 1, child, path + [move]))
    return None, None

# =========================
# GUI APPLICATION
# =========================
class PuzzleGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("8-Puzzle Solver (BFS & A*)")
        self.root.geometry("550x650")   # Bigger window
        self.root.resizable(False, False)

        # Random initial state at startup
        self.initial_state = generate_random_state()
        self.state = self.initial_state

        self.buttons = []
        self.create_grid()

        # Button Frame
        button_frame = tk.Frame(root)
        button_frame.pack(pady=10)

        tk.Button(button_frame, text="Solve with BFS", command=self.solve_bfs, width=15, height=2).grid(row=0, column=0, padx=5, pady=5)
        tk.Button(button_frame, text="Solve with A*", command=self.solve_astar, width=15, height=2).grid(row=0, column=1, padx=5, pady=5)
        tk.Button(button_frame, text="Restart", command=self.restart, width=15, height=2).grid(row=0, column=2, padx=5, pady=5)

        self.info = tk.Label(root, text="", font=("Arial", 14))
        self.info.pack(pady=10)

    def create_grid(self):
        frame = tk.Frame(self.root)
        frame.pack(pady=20)
        self.buttons.clear()
        for i in range(9):
            btn = tk.Label(frame, text="", width=6, height=3,
                           font=("Arial", 32), relief="solid", borderwidth=2)
            btn.grid(row=i // 3, column=i % 3, padx=5, pady=5)
            self.buttons.append(btn)
        self.update_grid()

    def update_grid(self):
        for i, val in enumerate(self.state):
            self.buttons[i]["text"] = "" if val == 0 else str(val)

    def animate(self, moves, index=0):
        if index >= len(moves):
            return
        move = moves[index]
        blank = get_blank_index(self.state)
        new_blank = blank + MOVES[move]
        lst = list(self.state)
        lst[blank], lst[new_blank] = lst[new_blank], lst[blank]
        self.state = tuple(lst)
        self.update_grid()
        self.root.after(500, lambda: self.animate(moves, index + 1))

    def solve_bfs(self):
        path, t = bfs(self.state)
        if path:
            self.info.config(text=f"BFS: {len(path)} moves | {t:.4f}s")
            self.animate(path)
        else:
            messagebox.showerror("Error", "No solution found")

    def solve_astar(self):
        path, t = a_star(self.state)
        if path:
            self.info.config(text=f"A*: {len(path)} moves | {t:.4f}s")
            self.animate(path)
        else:
            messagebox.showerror("Error", "No solution found")

    def restart(self):
        # New random puzzle
        self.initial_state = generate_random_state()
        self.state = self.initial_state
        self.info.config(text="New Random Puzzle")
        self.update_grid()

# =========================
# RUN
# =========================
if __name__ == "__main__":
    root = tk.Tk()
    app = PuzzleGUI(root)
    root.mainloop()
