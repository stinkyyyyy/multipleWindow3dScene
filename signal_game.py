import os
import sys
import random
import time

# --- Configuration ---
GRID_SIZE = 5
DELAY_PRINT = 0.05  # Slight delay for effect, if needed

# --- Colors ---
class Colors:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GREY = "\033[90m"

    # Backgrounds
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"

    @staticmethod
    def colorize(text, color):
        return f"{color}{text}{Colors.RESET}"

# --- Node Class ---
class Node:
    def __init__(self, x, y):
        self.x = x
        self.y = y

        # State
        self.is_connected = False # Is it physically linked to the network? (Visual/Logical)
        self.encryption_level = 0 # 0 = Vulnerable, 1 = Secured
        self.is_infected = False # Has the virus taken it?
        self.is_isolated = False # Is it quarantined (cannot be connected)?
        self.has_data = False # Does it contain a narrative fragment?
        self.decrypted = False # Has the player retrieved the data?

        # Internal Logic
        self.is_trap = False # Hidden infection?
        self.connections = [] # List of connected neighbors (Node objects)
        self.narrative = None # Narrative fragment if has_data

    def __repr__(self):
        return f"Node({self.x}, {self.y})"

# --- SignalGame Class ---
class SignalGame:
    def __init__(self):
        self.grid = [[Node(x, y) for y in range(GRID_SIZE)] for x in range(GRID_SIZE)]
        self.log_messages = []
        self.turn_count = 0
        self.game_over = False
        self.win = False

        # Resources
        self.keys = 5
        self.firewalls = 3
        self.traces = 2

        # Initial Setup
        self.setup_grid()

    def log(self, message):
        self.log_messages.append(message)
        if len(self.log_messages) > 5:
            self.log_messages.pop(0)

    def setup_grid(self):
        # 1. Root Node (0,0) - Safe & Encrypted
        root = self.grid[0][0]
        root.encryption_level = 1
        root.is_connected = True # Root is always part of the network

        # 2. Virus Source (4,4) - Infected
        virus_source = self.grid[4][4]
        virus_source.is_infected = True

        # 3. Place Data Packets
        data_nodes = []
        potential_locations = []
        for x in range(GRID_SIZE):
            for y in range(GRID_SIZE):
                if (x, y) != (0, 0) and (x, y) != (4, 4):
                    potential_locations.append(self.grid[x][y])

        # Select 3 distinct locations
        data_nodes = random.sample(potential_locations, 3)

        narratives = [
            "FRAGMENT: 'Project SIGNAL initial commit... AI containment protocols unstable.'",
            "FRAGMENT: 'Email: unauthorized access detected in Sector 7G. Locking down.'",
            "FRAGMENT: 'Log: They didn't build the firewall to keep us out. They built it to keep IT in.'",
            "FRAGMENT: 'Chat: Do not trust the root node. It lies.'"
        ]
        random.shuffle(narratives)

        for i, node in enumerate(data_nodes):
            node.has_data = True
            node.narrative = narratives[i]
            # One might be a trap? Let's decide randomly or strictly as user suggested "don't know if the node is also a virus trap"
            # User said "Option B: Nodes with data... don't know if... virus trap".
            # I'll make 1 of the data nodes a trap.
            if i == 0:
                node.is_trap = True

    def get_node(self, x, y):
        if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
            return self.grid[x][y]
        return None

    def get_adjacent_nodes(self, node):
        adj = []
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        for dx, dy in directions:
            nx, ny = node.x + dx, node.y + dy
            neighbor = self.get_node(nx, ny)
            if neighbor:
                adj.append(neighbor)
        return adj

    def are_adjacent(self, n1, n2):
        return abs(n1.x - n2.x) + abs(n1.y - n2.y) == 1

    # --- Actions ---

    def connect(self, x1, y1, x2, y2):
        n1 = self.get_node(x1, y1)
        n2 = self.get_node(x2, y2)

        if not n1 or not n2:
            return "Error: Invalid coordinates."

        if not self.are_adjacent(n1, n2):
            return "Error: Nodes must be adjacent."

        if n1.is_isolated or n2.is_isolated:
            return "Error: Cannot connect to an isolated node."

        # Check if already connected (in our logic, we just track connections)
        if n2 in n1.connections:
            return "Info: Already connected."

        # Connect
        n1.connections.append(n2)
        n2.connections.append(n1)

        # Mark as physically connected/active for logic
        # Note: "is_connected" in the requirements means "linked to network".
        # But here we track individual links.
        # We can use 'connections' list to determine connectivity.
        # But the prompt said: "is_connected (bool): Is it physically linked to the network?"
        # This might mean "linked to the Root". Let's update that logic dynamically or just treat it as "has at least one link".
        # Actually, "is_connected" property in Node seems redundant if we have adjacency list.
        # Let's keep it simple: If it has neighbors in `connections`, it's part of *a* network segment.

        return f"Connected ({x1},{y1}) <-> ({x2},{y2})."

    def encrypt(self, x, y):
        node = self.get_node(x, y)
        if not node: return "Error: Invalid coordinates."

        if self.keys <= 0:
            return "Error: No Keys remaining."

        if node.encryption_level > 0:
            return "Info: Node already encrypted."

        self.keys -= 1
        node.encryption_level = 1
        return f"Encrypted node ({x},{y})."

    def isolate(self, x, y):
        node = self.get_node(x, y)
        if not node: return "Error: Invalid coordinates."

        if self.firewalls <= 0:
            return "Error: No Firewalls remaining."

        if node.x == 0 and node.y == 0:
            return "Error: Cannot isolate Root."

        self.firewalls -= 1
        node.is_isolated = True

        # Sever all connections
        for neighbor in node.connections:
            if node in neighbor.connections:
                neighbor.connections.remove(node)
        node.connections = []

        return f"Isolated node ({x},{y}). Connection severed."

    def trace(self, x, y):
        node = self.get_node(x, y)
        if not node: return "Error: Invalid coordinates."

        if self.traces <= 0:
            return "Error: No Traces remaining."

        self.traces -= 1

        status = []
        if node.is_infected or node.is_trap:
            status.append("INFECTED")
            # If it was a trap, reveal it (make it openly infected so player knows)
            if node.is_trap:
                node.is_infected = True # Reveal infection
                node.is_trap = False # No longer a hidden trap
        else:
            status.append("SAFE")

        if node.has_data:
            status.append("DATA DETECTED")

        return f"Trace result for ({x},{y}): {', '.join(status)}"

    def has_path_to_root(self, start_node):
        # BFS to find (0,0)
        queue = [start_node]
        visited = {start_node}

        while queue:
            current = queue.pop(0)
            if current.x == 0 and current.y == 0:
                return True

            for neighbor in current.connections:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
        return False

    def decrypt(self, x, y):
        node = self.get_node(x, y)
        if not node: return "Error: Invalid coordinates."

        if not node.has_data:
            return "Error: No data on this node."

        if node.decrypted:
            return "Info: Already decrypted."

        # Check path to root
        if not self.has_path_to_root(node):
            return "Error: No active connection path to Root (0,0)."

        node.decrypted = True
        return f"DECRYPTED DATA: {node.narrative}"

    # --- Game Loop Logic ---

    def virus_spread(self):
        # Find all currently infected nodes (including hidden traps)
        infected_nodes = []
        for row in self.grid:
            for node in row:
                if node.is_infected or node.is_trap:
                    infected_nodes.append(node)

        newly_infected = []

        for node in infected_nodes:
            # Spread to connected neighbors
            # Logic: Connected (via connect command) AND NOT Isolated AND NOT Encrypted.
            for neighbor in node.connections:
                if not neighbor.is_infected and not neighbor.is_isolated and neighbor.encryption_level == 0:
                    newly_infected.append(neighbor)

        for node in newly_infected:
            node.is_infected = True

        if newly_infected:
            return f"WARNING: Virus spread to {len(newly_infected)} new nodes!"
        return None

    def check_game_state(self):
        # Check Loss
        root = self.grid[0][0]
        if root.is_infected:
            self.game_over = True
            self.win = False
            return "CRITICAL FAILURE: ROOT INFECTED. SYSTEM COMPROMISED."

        # Check Win
        all_data_decrypted = True
        for row in self.grid:
            for node in row:
                if node.has_data and not node.decrypted:
                    all_data_decrypted = False
                    break

        if all_data_decrypted:
            self.game_over = True
            self.win = True
            return "MISSION COMPLETE: ALL DATA SECURED."

        return None

    # --- Rendering ---

    def render(self):
        # Clear Screen
        os.system('cls' if os.name == 'nt' else 'clear')

        print(Colors.colorize("=== S I G N A L ===", Colors.BOLD + Colors.CYAN))
        print(f"Resources: Keys: {Colors.colorize(self.keys, Colors.YELLOW)} | Firewalls: {Colors.colorize(self.firewalls, Colors.RED)} | Traces: {Colors.colorize(self.traces, Colors.MAGENTA)}")
        print("-" * 40)

        # Render Grid
        for y in range(GRID_SIZE):
            # 1. Node Row
            row_str = ""
            for x in range(GRID_SIZE):
                node = self.grid[x][y]

                # Determine Symbol and Color
                symbol = "[ ]"
                color = Colors.WHITE

                if node.is_isolated:
                    symbol = "[!]"
                    color = Colors.GREY
                elif node.is_infected:
                    symbol = "[#]"
                    color = Colors.RED
                elif node.decrypted:
                    symbol = "[D]"
                    color = Colors.GREEN
                elif node.has_data:
                    # If it's a trap and not revealed (via trace/infection), it looks like data
                    # If it's just data, it looks like [?]
                    # Trace reveals type, but we handle visual state here
                    # "Nodes with data are marked with [?] from the start"
                    symbol = "[?]"
                    color = Colors.BLUE
                elif x == 0 and y == 0:
                    symbol = "[R]"
                    color = Colors.GREEN
                elif node.encryption_level > 0:
                    symbol = "[E]"
                    color = Colors.CYAN

                # Render Node
                row_str += Colors.colorize(symbol, color)

                # Render Horizontal Connection
                if x < GRID_SIZE - 1:
                    right_neighbor = self.grid[x+1][y]
                    if right_neighbor in node.connections:
                        row_str += Colors.colorize("---", Colors.WHITE)
                    else:
                        row_str += "   "

            print(row_str)

            # 2. Vertical Connection Row (between y and y+1)
            if y < GRID_SIZE - 1:
                vert_str = ""
                for x in range(GRID_SIZE):
                    node = self.grid[x][y]
                    bottom_neighbor = self.grid[x][y+1]

                    if bottom_neighbor in node.connections:
                        vert_str += Colors.colorize(" | ", Colors.WHITE)
                    else:
                        vert_str += "   "

                    # Spacing between vertical bars (matches H-connection width)
                    if x < GRID_SIZE - 1:
                        vert_str += "   "
                print(vert_str)

        print("-" * 40)
        # Render Log
        print("SYSTEM LOG:")
        for msg in self.log_messages:
            print(f"> {msg}")
        print("-" * 40)

# --- Main CLI Loop ---
def main():
    game = SignalGame()

    while not game.game_over:
        game.render()

        # Input
        try:
            command_input = input("CMD (connect/encrypt/isolate/trace/decrypt) > ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            sys.exit()

        parts = command_input.split()
        if not parts:
            continue

        cmd = parts[0]
        args = parts[1:]

        # Parse Coordinates Helper
        def parse_coords(arg_list, count=1):
            coords = []
            try:
                # Handle "x,y" format
                flat_args = []
                for arg in arg_list:
                    flat_args.extend(arg.split(','))

                # Filter empty strings if any
                flat_args = [x for x in flat_args if x]

                if len(flat_args) != count * 2:
                    return None

                for i in range(0, len(flat_args), 2):
                    x = int(flat_args[i])
                    y = int(flat_args[i+1])
                    coords.append((x, y))
                return coords
            except ValueError:
                return None

        result_msg = ""
        action_taken = False

        if cmd in ['exit', 'quit']:
            break

        elif cmd in ['connect', 'c']:
            coords = parse_coords(args, 2)
            if coords:
                result_msg = game.connect(coords[0][0], coords[0][1], coords[1][0], coords[1][1])
                action_taken = True # Even if failed? Logic says "Virus moves after every player action."
                # If command fails (e.g. invalid coords), should virus move?
                # Usually only valid moves trigger turns.
                if result_msg.startswith("Error"):
                    action_taken = False
            else:
                result_msg = "Usage: connect x1,y1 x2,y2"

        elif cmd in ['encrypt', 'e']:
            coords = parse_coords(args, 1)
            if coords:
                result_msg = game.encrypt(coords[0][0], coords[0][1])
                if not result_msg.startswith("Error"): action_taken = True
            else:
                result_msg = "Usage: encrypt x,y"

        elif cmd in ['isolate', 'i']:
            coords = parse_coords(args, 1)
            if coords:
                result_msg = game.isolate(coords[0][0], coords[0][1])
                if not result_msg.startswith("Error"): action_taken = True
            else:
                result_msg = "Usage: isolate x,y"

        elif cmd in ['trace', 't']:
            coords = parse_coords(args, 1)
            if coords:
                result_msg = game.trace(coords[0][0], coords[0][1])
                # Trace is an action? "Connecting blindly is how you get viruses; tracing is how you survive."
                # Usually scanning is an action.
                if not result_msg.startswith("Error"): action_taken = True
            else:
                result_msg = "Usage: trace x,y"

        elif cmd in ['decrypt', 'd']:
            coords = parse_coords(args, 1)
            if coords:
                result_msg = game.decrypt(coords[0][0], coords[0][1])
                # Decrypt is an action.
                if not result_msg.startswith("Error"): action_taken = True
            else:
                result_msg = "Usage: decrypt x,y"

        else:
            result_msg = "Unknown command."

        game.log(result_msg)

        if action_taken:
            # Check Win/Loss (Player Action might have won the game)
            state_msg = game.check_game_state()
            if state_msg:
                game.render()
                print("\n" + Colors.colorize(state_msg, Colors.BOLD + (Colors.GREEN if game.win else Colors.RED)))
                break

            # Virus Turn
            virus_msg = game.virus_spread()
            if virus_msg:
                game.log(Colors.colorize(virus_msg, Colors.RED))

            # Check Win/Loss (Virus Action might have lost the game)
            state_msg = game.check_game_state()
            if state_msg:
                game.render()
                print("\n" + Colors.colorize(state_msg, Colors.BOLD + (Colors.GREEN if game.win else Colors.RED)))
                break

if __name__ == "__main__":
    main()
