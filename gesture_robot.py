import tkinter as tk
import random
import cv2
import numpy as np

# =========================
# WAREHOUSE GRID LOGIC
# =========================
GRID_SIZE = 5
EMPTY = "-"
ROBOT = "A"
PICKUP = "P"
DROPOFF = "D"

class Warehouse:
    def __init__(self):
        self.grid = [[EMPTY]*GRID_SIZE for _ in range(GRID_SIZE)]
        self.robot_pos = (random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1))
        self.grid[self.robot_pos[0]][self.robot_pos[1]] = ROBOT

        # Place 2 random pick-up zones
        self.pickups = []
        for _ in range(2):
            while True:
                r, c = random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1)
                if self.grid[r][c] == EMPTY:
                    self.grid[r][c] = PICKUP
                    self.pickups.append((r,c))
                    break

        # Place 2 random drop-off zones
        self.dropoffs = []
        for _ in range(2):
            while True:
                r, c = random.randint(0, GRID_SIZE-1), random.randint(0, GRID_SIZE-1)
                if self.grid[r][c] == EMPTY:
                    self.grid[r][c] = DROPOFF
                    self.dropoffs.append((r,c))
                    break

        self.has_package = False

    def move_robot(self, direction):
        r, c = self.robot_pos
        if direction == "UP" and r>0:
            nr, nc = r-1, c
        elif direction == "DOWN" and r<GRID_SIZE-1:
            nr, nc = r+1, c
        elif direction == "LEFT" and c>0:
            nr, nc = r, c-1
        elif direction == "RIGHT" and c<GRID_SIZE-1:
            nr, nc = r, c+1
        else:
            return

        self.grid[r][c] = EMPTY
        self.robot_pos = (nr, nc)

        # Pick up package
        if (nr, nc) in self.pickups and not self.has_package:
            self.has_package = True
            self.pickups.remove((nr,nc))

        # Drop package
        if (nr, nc) in self.dropoffs and self.has_package:
            self.has_package = False

        self.grid[nr][nc] = ROBOT

# =========================
# GUI APPLICATION
# =========================
class WarehouseGUI:
    COLORS = {
        EMPTY: "#f0f0f0",
        ROBOT: "#00aaff",
        PICKUP: "#ffcc00",
        DROPOFF: "#00cc00"
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Keyboard-Controlled Warehouse Robot")
        self.root.configure(bg="#e0e0e0")

        # Responsive sizing
        self.cell_size = 60
        self.font_size = 16
        self.warehouse = Warehouse()
        self.labels = [[None]*GRID_SIZE for _ in range(GRID_SIZE)]

        self.create_grid()

        # Control buttons
        btn_frame = tk.Frame(root, bg="#e0e0e0")
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Restart", command=self.restart,
                  bg="#f44336", fg="white", font=("Arial",12), width=15).grid(row=0,column=0,padx=5,pady=5)

        # Status
        self.status = tk.Label(root, text="Use W/A/S/D to move the robot.", font=("Arial",14), bg="#e0e0e0")
        self.status.pack(pady=10)

        # Bind keyboard keys
        self.root.bind("<w>", lambda e: self.handle_key("UP"))
        self.root.bind("<s>", lambda e: self.handle_key("DOWN"))
        self.root.bind("<a>", lambda e: self.handle_key("LEFT"))
        self.root.bind("<d>", lambda e: self.handle_key("RIGHT"))
        self.root.bind("<W>", lambda e: self.handle_key("UP"))
        self.root.bind("<S>", lambda e: self.handle_key("DOWN"))
        self.root.bind("<A>", lambda e: self.handle_key("LEFT"))
        self.root.bind("<D>", lambda e: self.handle_key("RIGHT"))

    def create_grid(self):
        frame = tk.Frame(self.root, bg="#e0e0e0")
        frame.pack(pady=20)
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                lbl = tk.Label(frame, text=self.warehouse.grid[r][c],
                               width=self.cell_size//10, height=self.cell_size//20,
                               font=("Arial", self.font_size), relief="raised",
                               bg=self.COLORS[self.warehouse.grid[r][c]], borderwidth=3)
                lbl.grid(row=r, column=c, padx=3, pady=3)
                self.labels[r][c] = lbl

    def update_grid(self):
        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                val = self.warehouse.grid[r][c]
                self.labels[r][c]["text"] = val
                self.labels[r][c]["bg"] = self.COLORS[val]

        self.status.config(text=f"Robot has package: {'Yes' if self.warehouse.has_package else 'No'}")

    def handle_key(self, direction):
        self.warehouse.move_robot(direction)
        self.update_grid()

    def restart(self):
        self.warehouse = Warehouse()
        self.update_grid()
        self.status.config(text="Robot restarted! Use W/A/S/D to move.")

# =========================
# RUN
# =========================
if __name__ == "__main__":
    root = tk.Tk()
    app = WarehouseGUI(root)
    root.mainloop()
