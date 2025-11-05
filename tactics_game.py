import math
import time
import random

# --- 1. CONFIGURATION ---

# --- Grid Settings ---
GRID_WIDTH = 20
GRID_HEIGHT = 15

# --- Unit Base Stats (Type: [Health, Attack, Range, Movement, BaseMorale]) ---
UNIT_STATS = {
    "infantry": [100, 10, 1, 2, 100],
    "cavalry":  [80,  15, 1, 4, 80],
    "archer":   [60,  8,  5, 2, 70],
}

# --- Tactical Modifiers ---
RPS_BONUS = 1.5       # Rock-Paper-Scissors bonus
FLANK_BONUS = 1.5     # Attacking an already-engaged enemy
FLANK_MORALE_HIT = 25 # Extra morale damage from a flank
ROUT_THRESHOLD = 20   # Morale level at which unit routs


# --- 2. CORE CLASSES ---

class Unit:
    """ Represents a single 'block' on the battlefield. """
    def __init__(self, id, owner, unit_type, position):
        self.id = id
        self.owner = owner          # 'player1' or 'ai'
        self.unit_type = unit_type
        self.position = position    # (x, y) tuple

        stats = UNIT_STATS[unit_type]
        self.max_health = stats[0]
        self.health = stats[0]
        self.attack = stats[1]
        self.range = stats[2]
        self.movement = stats[3]
        self.max_morale = stats[4]
        self.morale = stats[4]
        
        self.is_routing = False

    def __repr__(self):
        # e.g., "IA" for AI Infantry, "CP" for Player1 Cavalry
        owner_char = self.owner[0].upper()
        type_char = self.unit_type[0].upper()
        return f"{type_char}{owner_char}"

    def take_damage(self, amount, is_flanked=False):
        """ Applies damage to health and morale. """
        if self.is_routing:
            amount *= 2 # Routing units take double damage
            
        self.health -= amount
        
        # --- Morale Hit ---
        morale_hit = amount * 0.5 # Base morale hit from damage
        if is_flanked:
            morale_hit += FLANK_MORALE_HIT
        
        self.morale -= morale_hit
        
        print(f"  > {self} takes {amount} damage, {morale_hit} morale hit.")

        if self.health <= 0:
            return "died"
            
        if not self.is_routing and self.morale <= ROUT_THRESHOLD:
            self.is_routing = True
            return "routed"
            
        return "survived"

class GameWorld:
    """ Manages the grid, units, and all game rules. """
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.grid = [[None for _ in range(width)] for _ in range(height)]
        self.units = []
        self.unit_id_counter = 0

    def add_unit(self, owner, unit_type, x, y):
        """ Creates and places a new unit on the battlefield. """
        if 0 <= x < self.width and 0 <= y < self.height and not self.grid[y][x]:
            self.unit_id_counter += 1
            unit = Unit(self.unit_id_counter, owner, unit_type, (x, y))
            self.grid[y][x] = unit
            self.units.append(unit)
            return True
        return False

    def remove_unit(self, unit):
        """ Removes a unit from the game. """
        x, y = unit.position
        self.grid[y][x] = None
        if unit in self.units:
            self.units.remove(unit)
        print(f"  ! {unit} at ({x}, {y}) has been destroyed.")

    def move_unit(self, unit, new_x, new_y):
        """ Moves a unit from its old position to a new one. """
        # Check bounds and if target is empty
        if 0 <= new_x < self.width and 0 <= new_y < self.height and not self.grid[new_y][new_x]:
            old_x, old_y = unit.position
            self.grid[old_y][old_x] = None
            self.grid[new_y][new_x] = unit
            unit.position = (new_x, new_y)
            return True
        return False

    def get_unit_at(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        return None

    def print_grid(self):
        """ Prints a simple text representation of the battlefield. """
        print("\n" + "---" * self.width)
        for y in range(self.height):
            row_str = "|"
            for x in range(self.width):
                cell = self.grid[y][x]
                if cell:
                    # Show routing units as lowercase
                    row_str += f" {str(cell).lower() if cell.is_routing else str(cell)} "
                else:
                    row_str += " .  "
            print(row_str + "|")
        print("---" * self.width)

    def get_distance(self, pos1, pos2):
        """ Calculates Manhattan distance. """
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])

    def is_flanked(self, attacker, defender):
        """ Checks if the defender is already engaged by an ally of the attacker. """
        adj_positions = [
            (defender.position[0] + 1, defender.position[1]),
            (defender.position[0] - 1, defender.position[1]),
            (defender.position[0], defender.position[1] + 1),
            (defender.position[0], defender.position[1] - 1),
        ]
        
        for pos in adj_positions:
            adj_unit = self.get_unit_at(pos[0], pos[1])
            # Is there a unit, is it not the attacker, and is it an ally?
            if adj_unit and adj_unit.id != attacker.id and adj_unit.owner == attacker.owner:
                return True
        return False

    def attack_unit(self, attacker, defender):
        """ Performs an attack, calculating all bonuses and applying damage. """
        if attacker.is_routing:
            print(f"{attacker} cannot attack, it is routing!")
            return

        print(f"{attacker.owner}'s {attacker} attacks {defender.owner}'s {defender}!")
        
        # 1. Base Damage
        damage = attacker.attack

        # 2. RPS Bonus
        if attacker.unit_type == "cavalry" and defender.unit_type == "archer":
            damage *= RPS_BONUS
            print("  > Cavalry bonus vs Archer!")
        elif attacker.unit_type == "archer" and defender.unit_type == "infantry":
            damage *= RPS_BONUS
            print("  > Archer bonus vs Infantry!")
        elif attacker.unit_type == "infantry" and defender.unit_type == "cavalry":
            damage *= RPS_BONUS
            print("  > Infantry bonus vs Cavalry!")

        # 3. Flank Bonus
        is_flanked = self.is_flanked(attacker, defender)
        if is_flanked:
            damage *= FLANK_BONUS
            print("  > Flank attack bonus!")

        # 4. Apply Damage and check results
        result = defender.take_damage(round(damage), is_flanked)
        
        if result == "died":
            self.remove_unit(defender)
        elif result == "routed":
            print(f"  ! {defender} at {defender.position} is routing!")


# --- 3. AI CONTROLLERS ---

class AIController:
    """ Base class for an AI player. """
    def __init__(self, world, owner):
        self.world = world
        self.owner = owner

    def get_my_units(self):
        return [u for u in self.world.units if u.owner == self.owner]

    def get_enemy_units(self):
        return [u for u in self.world.units if u.owner != self.owner]

    def choose_tactic(self, my_units, enemy_units):
        """ 
        COMMANDER AI: Analyzes the battlefield and selects a high-level tactic.
        THIS IS WHERE YOU WILL DO YOUR PRIMARY WORK.
        """
        # Default tactic
        return "charge"

    def execute_tactic(self, tactic, my_units, enemy_units):
        """ 
        SOLDIER AI: Gives individual orders to units based on the chosen tactic.
        """
        # This is the "Dumb AI" logic, which we will override in child classes
        for unit in my_units:
            if unit.is_routing:
                self.flee(unit, enemy_units)
            else:
                self.execute_role_charge(unit, enemy_units)

    def take_turn(self):
        """ Main entry point for the AI's turn. """
        print(f"\n--- {self.owner.upper()}'S TURN ---")
        my_units = self.get_my_units()
        enemy_units = self.get_enemy_units()

        if not my_units or not enemy_units:
            return # No units to command or no enemies to fight

        # 1. Perception & 2. Decision
        tactic = self.choose_tactic(my_units, enemy_units)
        print(f"Commander AI chooses tactic: {tactic.upper()}")

        # 3. Action & 4. Execution
        self.execute_tactic(tactic, my_units, enemy_units)
    
    # --- Unit Action Helpers ---
    
    def find_closest_unit(self, unit, target_list):
        """ Utility to find the closest unit in a list. """
        if not target_list:
            return None
        return min(target_list, key=lambda t: self.world.get_distance(unit.position, t.position))

    def move_towards(self, unit, target_pos):
        """ Simple 1-square move towards a target position. """
        x, y = unit.position
        tx, ty = target_pos
        
        dx, dy = tx - x, ty - y
        
        # Move in the direction of greatest distance
        if abs(dx) > abs(dy):
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y):
                return
        
        # Else, try moving in y
        new_y = y + 1 if dy > 0 else y - 1
        if self.world.move_unit(unit, x, new_y):
            return
            
        # If preferred move was blocked, try the other direction
        if abs(dx) <= abs(dy) and dx != 0:
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y):
                return

    def move_away_from(self, unit, target_pos):
        """ Simple 1-square move away from a target. """
        x, y = unit.position
        tx, ty = target_pos
        
        dx, dy = x - tx, y - ty # Reversed logic
        
        if abs(dx) > abs(dy):
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y):
                return
        
        new_y = y + 1 if dy > 0 else y - 1
        self.world.move_unit(unit, x, new_y) # Try y (or fallback)

    # --- Unit "Role" Execution ---

    def execute_role_charge(self, unit, targets):
        """ Basic Role: Find closest enemy and attack it. """
        target = self.find_closest_unit(unit, targets)
        if not target:
            return

        dist = self.world.get_distance(unit.position, target.position)
        
        if dist <= unit.range:
            self.world.attack_unit(unit, target)
        elif unit.movement > 0:
            # Move towards target for N steps
            for _ in range(unit.movement):
                if self.world.get_distance(unit.position, target.position) > unit.range:
                    self.move_towards(unit, target.position)
                else:
                    break # Stop once in range

    def execute_role_skirmish(self, unit, targets):
        """ Archer Role: Attack if in range, flee if too close. """
        target = self.find_closest_unit(unit, targets)
        if not target:
            return
            
        dist = self.world.get_distance(unit.position, target.position)
        
        if dist <= 2 and unit.movement > 0: # Too close!
            print(f"  > {unit} is too close, moving away.")
            self.move_away_from(unit, target.position)
        elif dist <= unit.range: # Ideal range
            self.world.attack_unit(unit, target)
        elif unit.movement > 0: # Too far
            self.move_towards(unit, target.position)

    def flee(self, unit, enemy_units):
        """ Fleeing unit moves away from the closest enemy. """
        print(f"  > {unit} is routing and flees!")
        closest_enemy = self.find_closest_unit(unit, enemy_units)
        if closest_enemy and unit.movement > 0:
            for _ in range(unit.movement):
                self.move_away_from(unit, closest_enemy.position)
        
        # Chance to recover morale if no enemies are nearby
        if closest_enemy and self.world.get_distance(unit.position, closest_enemy.position) > 8:
             unit.morale += 10
             if unit.morale > ROUT_THRESHOLD * 2: # Recovered
                 unit.is_routing = False
                 print(f"  > {unit} has recovered its morale!")


class SimpleDumbAI(AIController):
    """ DUMB AI: Your test opponent. It only knows how to charge. """
    def choose_tactic(self, my_units, enemy_units):
        return "charge"
        
    def execute_tactic(self, tactic, my_units, enemy_units):
        # Override to only execute the "charge" role, regardless of tactic
        for unit in my_units:
            if unit.is_routing:
                self.flee(unit, enemy_units)
            else:
                self.execute_role_charge(unit, enemy_units)

class TacticalAI(AIController):
    """ SMART AI: This is your AI. """
    def choose_tactic(self, my_units, enemy_units):
        """ YOUR COMMANDER AI BRAIN GOES HERE """
        
        # Simple perception: Are there archers to flank?
        enemy_archers = [u for u in enemy_units if u.unit_type == "archer"]
        enemy_infantry = [u for u in enemy_units if u.unit_type == "infantry"]
        
        if enemy_archers and enemy_infantry:
            # This is the "Infantry Wall, Archers Behind" scenario
            return "hammer_and_anvil"
        else:
            # Default to a simple charge if the formation is not recognized
            return "charge"

    def execute_tactic(self, tactic, my_units, enemy_units):
        """ YOUR SOLDIER AI BRAIN GOES HERE """
        
        if tactic == "hammer_and_anvil":
            enemy_archers = [u for u in enemy_units if u.unit_type == "archer"]
            enemy_infantry = [u for u in enemy_units if u.unit_type == "infantry"]
            
            for unit in my_units:
                if unit.is_routing:
                    self.flee(unit, enemy_units)
                    continue
                
                if unit.unit_type == "infantry":
                    # Role "PIN": Attack the enemy infantry
                    self.execute_role_charge(unit, enemy_infantry if enemy_infantry else enemy_units)
                
                elif unit.unit_type == "cavalry":
                    # Role "FLANK": Go for the archers
                    self.execute_role_charge(unit, enemy_archers if enemy_archers else enemy_units)

                elif unit.unit_type == "archer":
                    # Role "SKIRMISH": Fire at the infantry line
                    self.execute_role_skirmish(unit, enemy_infantry if enemy_infantry else enemy_units)

        else:
            # Fallback for "charge" or other tactics
            for unit in my_units:
                if unit.is_routing:
                    self.flee(unit, enemy_units)
                else:
                    self.execute_role_charge(unit, enemy_units)


# --- 4. MAIN GAME LOOP ---

if __name__ == "__main__":
    
    # 1. Setup
    world = GameWorld(GRID_WIDTH, GRID_HEIGHT)
    
    # This is the "Dumb AI" (Player 1)
    dumb_ai = SimpleDumbAI(world, 'player1')

    # This is *YOUR* "Smart AI" (Player 2)
    smart_ai = TacticalAI(world, 'ai')
    
    # --- Set up the "Dumb AI" (Player 1) formation ---
    # "Infantry Wall, Archers Behind"
    for i in range(5):
        world.add_unit('player1', 'infantry', 7 + i, 11)
    world.add_unit('player1', 'archer', 8, 12)
    world.add_unit('player1', 'archer', 10, 12)

    # --- Set up *YOUR* "Smart AI" (AI) formation ---
    # "Mixed Group"
    for i in range(4):
        world.add_unit('ai', 'infantry', 8 + i, 2)
    world.add_unit('ai', 'cavalry', 5, 2)
    world.add_unit('ai', 'cavalry', 14, 2)
    world.add_unit('ai', 'archer', 9, 1)

    # 2. Run Simulation
    world.print_grid()
    
    for turn in range(50): # Max 50 turns
        print(f"\n==================== TURN {turn + 1} ====================")
        
        # Your Smart AI's turn
        smart_ai.take_turn()
        world.print_grid()
        
        # Check for game over
        if not dumb_ai.get_my_units():
            print("\n*** TACTICAL AI (ai) WINS! ***")
            break
            
        time.sleep(1) # Pause to watch the action
        
        # The Dumb AI's turn
        dumb_ai.take_turn()
        world.print_grid()
        
        # Check for game over
        if not smart_ai.get_my_units():
            print("\n*** DUMB AI (player1) WINS! ***")
            break
            
        time.sleep(1) # Pause to watch the action
        
    print("\n--- SIMULATION END ---")