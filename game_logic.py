# game_logic.py
# Contains all game state, rules, units, and AI.
# Now includes the advanced morale system.

import math
import random

# --- 1. CONFIGURATION (LOGIC) ---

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
FLANK_BONUS = 1.5     # Attacker's damage bonus for flanking
SURGED_BONUS = 1.2    # Attacker's damage bonus for high morale

# --- Morale Configuration ---
MORALE_SURGED_THRESHOLD = 90  # Morale level for "Surged" bonus
MORALE_ROUT_THRESHOLD = 20    # Morale level for "Routing"
MORALE_BROKEN_THRESHOLD = 0   # Morale level for "Broken" (removed from game)

# Morale Triggers (One-time hits)
MORALE_HIT_RANGED = 5       # Morale hit from being shot
MORALE_HIT_FLANKED = 10     # Morale hit from being flanked
MORALE_HIT_REAR = 15        # Morale hit from being attacked in the rear
MORALE_HIT_GENERAL_DIES = 20 # Global morale hit when your general dies
MORALE_RALLY_BONUS = 30     # Morale recovered when rallying near a general

# Morale Modifiers (Persistent)
GENERAL_AURA_DISTANCE = 5   # Radius of the general's aura
GENERAL_MORALE_BUFFER = 0.5 # Morale damage taken is halved near a general


# --- 2. CORE CLASSES ---

class Unit:
    """ Represents a single 'block' on the battlefield. """
    def __init__(self, id, owner, unit_type, position, is_general=False):
        self.id = id
        self.owner = owner
        self.unit_type = unit_type
        self.position = position
        self.is_general = is_general # <-- NEW: General flag

        stats = UNIT_STATS[unit_type]
        self.max_health = stats[0]
        self.health = stats[0]
        self.attack = stats[1]
        self.range = stats[2]
        self.movement = stats[3]
        self.max_morale = stats[4]
        self.morale = stats[4]
        
        self.is_routing = False # This is now a *consequence* of morale state

    def __repr__(self):
        owner_char = self.owner[0].upper()
        type_char = self.unit_type[0].upper()
        # Add a star for the general
        general_char = "*" if self.is_general else ""
        return f"{type_char}{owner_char}{general_char}"

    def get_morale_state(self):
        """ Returns the unit's current morale state as a string. """
        if self.morale <= MORALE_BROKEN_THRESHOLD:
            return "Broken"
        if self.morale <= MORALE_ROUT_THRESHOLD:
            return "Routing"
        if self.morale >= MORALE_SURGED_THRESHOLD:
            return "Surged"
        return "Steady"
        
    def apply_damage_and_morale(self, damage, morale_hit):
        """ Applies health and morale damage, then checks the unit's new state. """
        
        # Apply health damage
        if self.is_routing:
            damage *= 1.5 # Routing units take extra damage
        self.health -= damage
        
        # Apply morale damage
        self.morale -= morale_hit
        
        print(f"  > {self} takes {damage} damage, {morale_hit} morale hit.")
        
        # Check and return the new state
        return self.check_morale_state()

    def check_morale_state(self):
        """ Checks health and morale to update status. Returns 'died', 'broken', etc. """
        if self.health <= 0:
            return "died" # Unit is killed
            
        state = self.get_morale_state()
        
        if state == "Broken":
            self.is_routing = True
            return "broken" # Unit flees the field
        elif state == "Routing":
            if not self.is_routing:
                print(f"  ! {self} at {self.position} is routing!")
                self.is_routing = True
            return "routed" # Unit is fleeing
        elif state == "Steady":
            if self.is_routing:
                print(f"  > {self} has recovered its morale!")
                self.is_routing = False
            return "survived"
        
        return "survived" # Surged or Steady


class GameWorld:
    """ Manages the grid, units, and all game rules. """
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.grid = [[None for _ in range(width)] for _ in range(height)]
        self.units = []
        self.unit_id_counter = 0
        self.moves_this_turn = []

    def add_unit(self, owner, unit_type, x, y, is_general=False): # <-- NEW: is_general flag
        if 0 <= x < self.width and 0 <= y < self.height and not self.grid[y][x]:
            self.unit_id_counter += 1
            unit = Unit(self.unit_id_counter, owner, unit_type, (x, y), is_general)
            self.grid[y][x] = unit
            self.units.append(unit)
            return True
        return False

    def remove_unit(self, unit):
        old_x, old_y = unit.position
        self.grid[old_y][old_x] = None
        if unit in self.units:
            self.units.remove(unit)
        print(f"  ! {unit} at ({old_x}, {old_y}) has been removed.")
        
        # --- NEW: General death check ---
        if unit.is_general:
            print(f"  !!! The general for {unit.owner} has fallen!")
            self.apply_global_morale_hit(unit.owner, MORALE_HIT_GENERAL_DIES)
        # --------------------------------

    def move_unit(self, unit, new_x, new_y):
        if 0 <= new_x < self.width and 0 <= new_y < self.height and not self.grid[new_y][new_x]:
            old_x, old_y = unit.position
            self.grid[old_y][old_x] = None
            self.grid[new_y][new_x] = unit
            unit.position = (new_x, new_y)
            self.moves_this_turn.append(((old_x, old_y), (new_x, new_y)))
            return True
        return False

    def clear_turn_moves(self):
        self.moves_this_turn.clear()

    def get_unit_at(self, x, y):
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x]
        return None

    def get_distance(self, pos1, pos2):
        return abs(pos1[0] - pos2[0]) + abs(pos1[1] - pos2[1])

    # --- NEW: General and Army helper methods ---
    def get_general(self, owner):
        """ Finds the general for a given owner. """
        for unit in self.units:
            if unit.owner == owner and unit.is_general:
                return unit
        return None

    def get_army_center(self, owner):
        """ Finds the average position of an army. """
        owner_units = [u for u in self.units if u.owner == owner]
        if not owner_units:
            return (0, 0)
        avg_x = sum(u.position[0] for u in owner_units) / len(owner_units)
        avg_y = sum(u.position[1] for u in owner_units) / len(owner_units)
        return (avg_x, avg_y)
        
    def is_rear_attack(self, attacker, defender):
        """ 
        Checks if an attack is from the 'rear'.
        We fake this by seeing if the attacker is 'behind' the defender
        relative to the defender's army's center.
        """
        army_center = self.get_army_center(defender.owner)
        def_y, center_y, att_y = defender.position[1], army_center[1], attacker.position[1]

        # If army center is 'north' (lower y), 'rear' is 'south' (higher y)
        if center_y < def_y and att_y > def_y:
            return True
        # If army center is 'south' (higher y), 'rear' is 'north' (lower y)
        if center_y > def_y and att_y < def_y:
            return True
        return False

    def apply_global_morale_hit(self, owner_hit, amount):
        """ Applies a morale hit to all units of a specific owner. """
        for unit in self.units:
            if unit.owner == owner_hit:
                unit.morale -= amount
                unit.check_morale_state() # Check if this causes a rout/break

    # ------------------------------------------

    def is_flanked(self, attacker, defender):
        """ 
        This is the *Offensive* check: Does the attacker get a flank bonus?
        Checks if the defender is already engaged by an ally of the attacker. 
        """
        adj_positions = [
            (defender.position[0] + 1, defender.position[1]),
            (defender.position[0] - 1, defender.position[1]),
            (defender.position[0], defender.position[1] + 1),
            (defender.position[0], defender.position[1] - 1),
        ]
        
        for pos in adj_positions:
            adj_unit = self.get_unit_at(pos[0], pos[1])
            if adj_unit and adj_unit.id != attacker.id and adj_unit.owner == attacker.owner:
                return True
        return False

    def attack_unit(self, attacker, defender):
        """ Performs an attack, calculating all bonuses and applying damage. """
        if attacker.is_routing:
            print(f"{attacker} cannot attack, it is routing!")
            return

        print(f"{attacker.owner}'s {attacker} attacks {defender.owner}'s {defender}!")
        
        # --- 1. Calculate Damage ---
        damage = attacker.attack

        # RPS Bonus
        if attacker.unit_type == "cavalry" and defender.unit_type == "archer":
            damage *= RPS_BONUS
        elif attacker.unit_type == "archer" and defender.unit_type == "infantry":
            damage *= RPS_BONUS
        elif attacker.unit_type == "infantry" and defender.unit_type == "cavalry":
            damage *= RPS_BONUS

        # Flank Bonus (for attacker)
        is_flank_attack = self.is_flanked(attacker, defender)
        if is_flank_attack:
            damage *= FLANK_BONUS
            print("  > Flank attack bonus!")

        # Surged Bonus (for attacker)
        if attacker.get_morale_state() == "Surged":
            damage *= SURGED_BONUS
            print("  > Attacker is Surged! +Damage!")
            
        damage = round(damage)

        # --- 2. Calculate Morale Hit ---
        morale_hit = damage * 0.25 # Base morale hit from sustaining losses
        
        # Taking Ranged Fire
        if attacker.range > 1:
            morale_hit += MORALE_HIT_RANGED
            
        # Attacked on Flank
        if is_flank_attack:
            morale_hit += MORALE_HIT_FLANKED
            
        # Attacked in Rear
        if self.is_rear_attack(attacker, defender):
            morale_hit += MORALE_HIT_REAR
            
        # General's Aura (Buffer)
        defender_general = self.get_general(defender.owner)
        if defender_general:
            dist = self.get_distance(defender.position, defender_general.position)
            if dist <= GENERAL_AURA_DISTANCE:
                morale_hit *= GENERAL_MORALE_BUFFER
                print("  > Defender is near their general! Morale hit reduced.")

        morale_hit = round(morale_hit)

        # --- 3. Apply Damage and Morale ---
        result = defender.apply_damage_and_morale(damage, morale_hit)
        
        if result == "died":
            self.remove_unit(defender)
        elif result == "broken":
            print(f"  ! {defender} at {defender.position} has BROKEN and fled the field!")
            self.remove_unit(defender)


# --- 3. AI CONTROLLERS ---

class AIController:
    """ Base class for an AI player. """
    def __init__(self, world, owner):
        self.world = world
        self.owner = owner

    def get_my_units(self):
        # We now must filter out units that are still in world.units but are routing/broken
        # No, remove_unit handles this. We just need to get units.
        return [u for u in self.world.units if u.owner == self.owner]

    def get_enemy_units(self):
        return [u for u in self.world.units if u.owner != self.owner]

    def choose_tactic(self, my_units, enemy_units):
        return "charge"

    def execute_tactic(self, tactic, my_units, enemy_units):
        # Base logic: just charge
        for unit in my_units:
            if unit.is_routing:
                self.flee(unit, enemy_units)
            else:
                self.execute_role_charge(unit, enemy_units)

    def take_turn(self):
        print(f"\n--- {self.owner.upper()}'S TURN ---")
        my_units = self.get_my_units()
        enemy_units = self.get_enemy_units()

        if not my_units or not enemy_units:
            return

        tactic = self.choose_tactic(my_units, enemy_units)
        print(f"Commander AI chooses tactic: {tactic.upper()}")

        self.execute_tactic(tactic, my_units, enemy_units)
    
    def find_closest_unit(self, unit, target_list):
        if not target_list:
            return None
        return min(target_list, key=lambda t: self.world.get_distance(unit.position, t.position))

    def move_towards(self, unit, target_pos):
        """ Simple 1-square move towards a target position. Returns True on success."""
        x, y = unit.position
        tx, ty = target_pos
        
        dx, dy = tx - x, ty - y

        if dx == 0 and dy == 0:
            return False # Already at target

        # Move in the direction of greatest distance
        if abs(dx) > abs(dy):
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y):
                return True # <-- MODIFIED
        
        # Else, try moving in y
        new_y = y + 1 if dy > 0 else y - 1
        if self.world.move_unit(unit, x, new_y):
            return True # <-- MODIFIED
            
        # If preferred move was blocked, try the other direction
        if abs(dx) <= abs(dy) and dx != 0:
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y):
                return True # <-- MODIFIED
        
        return False # <-- MODIFIED (no move was possible)

    def move_away_from(self, unit, target_pos):
        x, y = unit.position
        tx, ty = target_pos
        dx, dy = x - tx, y - ty
        
        if abs(dx) > abs(dy):
            new_x = x + 1 if dx > 0 else x - 1
            if self.world.move_unit(unit, new_x, y): return
        
        new_y = y + 1 if dy > 0 else y - 1
        self.world.move_unit(unit, x, new_y)

    def execute_role_charge(self, unit, targets):
        target = self.find_closest_unit(unit, targets)
        if not target: return

        dist = self.world.get_distance(unit.position, target.position)
        
        if dist <= unit.range:
            self.world.attack_unit(unit, target)
        elif unit.movement > 0:
            for _ in range(unit.movement):
                if self.world.get_distance(unit.position, target.position) > unit.range:
                    self.move_towards(unit, target.position)
                else: break

    def execute_role_hold_line(self, unit, targets):
        """ 
        Infantry Role: Advance 1 step, or attack if in range.
        This creates a slow, solid advance instead of a "charge".
        """
        target = self.find_closest_unit(unit, targets)
        if not target:
            return

        dist = self.world.get_distance(unit.position, target.position)
        
        if dist <= unit.range:
            # In range, attack!
            self.world.attack_unit(unit, target)
        elif unit.movement > 0:
            # Not in range, advance just ONE square
            print(f"  > {unit} advancing to hold the line.")
            self.move_towards(unit, target.position)


    # game_logic.py

    # ... (inside SolidLineAI or AIController class) ...

    def execute_role_flank(self, unit, enemy_infantry, enemy_archers, enemy_units):
        """ 
        Cavalry Role: 
        Uses full movement to get to a flank X, then charges.
        Re-evaluates every step.
        """
        
        # 1. HUNT isolated archers (This is a priority)
        closest_easy_target = self.find_closest_unit(unit, enemy_archers)
        if closest_easy_target:
            closest_inf_to_target = self.find_closest_unit(closest_easy_target, enemy_infantry)
            dist_inf_to_target = 100
            if closest_inf_to_target:
                dist_inf_to_target = self.world.get_distance(closest_easy_target.position, closest_inf_to_target.position)
            
            # If archer is far from its infantry friends, charge it
            if (dist_inf_to_target > 5 or not enemy_infantry) and unit.movement > 0:
                print(f"  > {unit} sees an undefended archer! Charging.")
                # Use full movement to charge the archer
                for _ in range(unit.movement):
                    if self.world.get_distance(unit.position, closest_easy_target.position) <= unit.range:
                        self.world.attack_unit(unit, closest_easy_target)
                        return # Attacked, end turn
                    if not self.move_towards(unit, closest_easy_target.position):
                        break # Can't move
                return # Moved, end turn

        # 2. No infantry to flank? Just charge the closest enemy
        if not enemy_infantry:
            self.execute_role_charge(unit, enemy_units)
            print(f"  > {unit} No infantry to flank! Charging.")
            return

        # 3. MOVE TO FLANK
        # Find the edges of the enemy infantry line
        min_x = min(u.position[0] for u in enemy_infantry)
        max_x = max(u.position[0] for u in enemy_infantry)
        
        # Determine our flank's X-coordinate target
        flank_x_target = 0
        if unit.position[0] < self.world.width / 2: # We are on the left
            flank_x_target = max(0, min_x - 4) # Go 4 squares left of the line's edge
        else: # We are on the right
            flank_x_target = min(self.world.width - 1, max_x + 4) # Go 4 squares right
            
        # Use full movement to get into position and attack
        for _ in range(unit.movement):
            current_x, current_y = unit.position
            
            # Check for attack *every step*
            closest_enemy = self.find_closest_unit(unit, enemy_units)
            if closest_enemy and self.world.get_distance(unit.position, closest_enemy.position) <= unit.range:
                print(f"  > {unit} is in range and attacking!")
                self.world.attack_unit(unit, closest_enemy)
                return # Attacked, end turn

            # STAGE 1: Are we at the correct X-coordinate?
            if current_x != flank_x_target:
                # No: Move horizontally one step
                print(f"  > {unit} moving to X-flank position at x={flank_x_target}")
                target_stage1 = (flank_x_target, current_y)
                if not self.move_towards(unit, target_stage1):
                    break # Stop if we can't move
            
            # STAGE 2: We are at the correct X. Charge nearest infantry.
            else:
                print(f"  > {unit} at flank X, charging nearest infantry!")
                self.execute_role_charge(unit, enemy_infantry)
                break


    def execute_role_skirmish(self, unit, targets):
        target = self.find_closest_unit(unit, targets)
        if not target: return
            
        dist = self.world.get_distance(unit.position, target.position)
        
        if dist <= 2 and unit.movement > 0:
            print(f"  > {unit} is too close, moving away.")
            self.move_away_from(unit, target.position)
        elif dist <= unit.range:
            self.world.attack_unit(unit, target)
        elif unit.movement > 0:
            self.move_towards(unit, target.position)


    def flee(self, unit, enemy_units):
        """ 
        Unit flees, but now also has a chance to rally.
        """
        print(f"  > {unit} is routing and flees!")
        
        # --- NEW: Rally Logic ---
        general = self.world.get_general(unit.owner)
        if general:
            dist = self.world.get_distance(unit.position, general.position)
            if dist <= GENERAL_AURA_DISTANCE:
                print(f"  > {unit} is near its general and rallies!")
                unit.morale += MORALE_RALLY_BONUS
                unit.check_morale_state() # This will flip is_routing if morale is high enough
                # If it's no longer routing, it can act
                if not unit.is_routing:
                    self.execute_role_charge(unit, enemy_units)
                    return # Don't flee
        # ------------------------
        
        # Standard flee logic
        closest_enemy = self.find_closest_unit(unit, enemy_units)
        if closest_enemy and unit.movement > 0:
            for _ in range(unit.movement):
                self.move_away_from(unit, closest_enemy.position)
        

class SimpleDumbAI(AIController):
    """ DUMB AI: Your test opponent. It only knows how to charge. """
    def choose_tactic(self, my_units, enemy_units):
        return "charge"
        
    def execute_tactic(self, tactic, my_units, enemy_units):
        for unit in my_units:
            if unit.is_routing:
                self.flee(unit, enemy_units)
            else:
                self.execute_role_charge(unit, enemy_units)

class SolidLineAI(AIController):
    """
    NEW AI: Focuses on maintaining a solid infantry front
    and using cavalry to flank.
    """
    def choose_tactic(self, my_units, enemy_units):
        # This AI only has one tactic
        return "solid_front_flank"

    def execute_tactic(self, tactic, my_units, enemy_units):
        
        # --- Perception ---
        # Find all enemy unit types
        enemy_infantry = [u for u in enemy_units if u.unit_type == "infantry"]
        enemy_archers = [u for u in enemy_units if u.unit_type == "archer"]
        
        # --- Role Assignment ---
        for unit in my_units:
            if unit.is_routing:
                self.flee(unit, enemy_units)
                continue
            
            # --- Infantry Role ---
            if unit.unit_type == "infantry":
                # Target enemy infantry first, otherwise all enemies
                targets = enemy_infantry if enemy_infantry else enemy_units
                self.execute_role_hold_line(unit, targets)
            
            # --- Cavalry Role ---
            elif unit.unit_type == "cavalry":
                self.execute_role_flank(unit, enemy_infantry, enemy_archers, enemy_units)
            
            # --- Archer Role ---
            elif unit.unit_type == "archer":
                # Target infantry first, then anything
                targets = enemy_infantry if enemy_infantry else enemy_units
                self.execute_role_skirmish(unit, targets)

class TacticalAI(AIController):
    """ SMART AI: This is your AI. """
    def choose_tactic(self, my_units, enemy_units):
        enemy_archers = [u for u in enemy_units if u.unit_type == "archer"]
        enemy_infantry = [u for u in enemy_units if u.unit_type == "infantry"]
        
        if enemy_archers and enemy_infantry:
            return "hammer_and_anvil"
        else:
            return "charge"

    def execute_tactic(self, tactic, my_units, enemy_units):
        
        if tactic == "hammer_and_anvil":
            enemy_archers = [u for u in enemy_units if u.unit_type == "archer"]
            enemy_infantry = [u for u in enemy_units if u.unit_type == "infantry"]
            
            for unit in my_units:
                if unit.is_routing:
                    self.flee(unit, enemy_units)
                    continue
                
                if unit.unit_type == "infantry":
                    self.execute_role_charge(unit, enemy_infantry if enemy_infantry else enemy_units)
                elif unit.unit_type == "cavalry":
                    self.execute_role_charge(unit, enemy_archers if enemy_archers else enemy_units)
                elif unit.unit_type == "archer":
                    self.execute_role_skirmish(unit, enemy_infantry if enemy_infantry else enemy_units)
        else:
            for unit in my_units:
                if unit.is_routing:
                    self.flee(unit, enemy_units)
                else:
                    self.execute_role_charge(unit, enemy_units)