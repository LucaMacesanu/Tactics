# visualization.py
# Contains all drawing code.
# It imports game_logic to get grid dimensions and render the world state.

import pygame
import math
# Import the grid dimensions from the logic file
from game_logic import GRID_WIDTH, GRID_HEIGHT

# --- 1. CONFIGURATION (VISUAL) ---
CELL_SIZE = 40 # Size of each grid cell in pixels
SCREEN_WIDTH = GRID_WIDTH * CELL_SIZE
SCREEN_HEIGHT = GRID_HEIGHT * CELL_SIZE
TURN_DELAY_MS = 2000 # 1 second delay between turns

# --- Colors (R, G, B) ---
COLOR_BLACK = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_GRID = (40, 40, 40)
COLOR_HEALTH = (0, 200, 0)
COLOR_MORALE = (0, 100, 255)
COLOR_DAMAGE = (100, 0, 0)
COLOR_MOVE_ARROW = (255, 255, 0, 150)

# AI/Player Colors
COLOR_AI_SMART = (50, 150, 255) # Blue
COLOR_AI_DUMB = (255, 50, 50)  # Red
COLOR_ROUTING = (120, 120, 120) # Gray


# --- 2. DRAWING FUNCTIONS ---

def draw_move_arrows(screen, moves):
    """ Draws arrows for all moves made this turn. """
    if not moves:
        return

    for start_pos, end_pos in moves:
        # 1. Get pixel coordinates for start and end centers
        start_px = (start_pos[0] * CELL_SIZE + CELL_SIZE // 2, 
                    start_pos[1] * CELL_SIZE + CELL_SIZE // 2)
        end_px = (end_pos[0] * CELL_SIZE + CELL_SIZE // 2, 
                  end_pos[1] * CELL_SIZE + CELL_SIZE // 2)

        # 2. Draw the main line
        pygame.draw.line(screen, COLOR_MOVE_ARROW, start_px, end_px, 2)
        
        # 3. Draw the arrowhead
        try:
            dx = start_px[0] - end_px[0]
            dy = start_px[1] - end_px[1]
            len_vec = math.sqrt(dx*dx + dy*dy)
            if len_vec == 0: continue

            # Normalized direction vector (from end to start)
            udx, udy = dx / len_vec, dy / len_vec
            arrow_size = 10 
            angle = math.pi / 6 # 30 degrees

            # Point 1 (left wing)
            p1_x = end_px[0] + (udx * math.cos(angle) - udy * math.sin(angle)) * arrow_size
            p1_y = end_px[1] + (udy * math.cos(angle) + udx * math.sin(angle)) * arrow_size

            # Point 2 (right wing)
            p2_x = end_px[0] + (udx * math.cos(-angle) - udy * math.sin(-angle)) * arrow_size
            p2_y = end_px[1] + (udy * math.cos(-angle) + udx * math.sin(-angle)) * arrow_size
            
            pygame.draw.polygon(screen, COLOR_MOVE_ARROW, [end_px, (p1_x, p1_y), (p2_x, p2_y)])
        except Exception as e:
            # Catch any math errors (like division by zero)
            print(f"Error drawing arrow: {e}")

def draw_grid(screen):
    """ Draws the background grid lines. """
    for x in range(0, SCREEN_WIDTH, CELL_SIZE):
        pygame.draw.line(screen, COLOR_GRID, (x, 0), (x, SCREEN_HEIGHT))
    for y in range(0, SCREEN_HEIGHT, CELL_SIZE):
        pygame.draw.line(screen, COLOR_GRID, (0, y), (SCREEN_WIDTH, y))

def draw_units(screen, world):
    """ Draws all units on the board. """
    for unit in world.units:
        # Calculate pixel position
        px = unit.position[0] * CELL_SIZE
        py = unit.position[1] * CELL_SIZE
        
        # Determine color
        if unit.is_routing:
            color = COLOR_ROUTING
        elif unit.owner == 'ai':
            color = COLOR_AI_SMART
        else:
            color = COLOR_AI_DUMB
            
        # Draw shape based on unit type
        center_x, center_y = px + CELL_SIZE // 2, py + CELL_SIZE // 2
        
        if unit.unit_type == 'infantry':
            pygame.draw.rect(screen, color, (px + 2, py + 2, CELL_SIZE - 4, CELL_SIZE - 4))
        elif unit.unit_type == 'cavalry':
            pygame.draw.circle(screen, color, (center_x, center_y), CELL_SIZE // 2 - 2)
        elif unit.unit_type == 'archer':
            points = [
                (center_x, py + 2),
                (px + 2, py + CELL_SIZE - 2),
                (px + CELL_SIZE - 2, py + CELL_SIZE - 2)
            ]
            pygame.draw.polygon(screen, color, points)

        # Draw Health Bar
        if unit.health > 0:
            health_pct = unit.health / unit.max_health
            health_bar_width = int((CELL_SIZE - 4) * health_pct)
            pygame.draw.rect(screen, COLOR_DAMAGE, (px + 2, py + 2, CELL_SIZE - 4, 5))
            pygame.draw.rect(screen, COLOR_HEALTH, (px + 2, py + 2, health_bar_width, 5))

        # Draw Morale Bar
        if unit.morale > 0:
            morale_pct = unit.morale / unit.max_morale
            morale_bar_width = int((CELL_SIZE - 4) * morale_pct)
            pygame.draw.rect(screen, COLOR_DAMAGE, (px + 2, py + 9, CELL_SIZE - 4, 5))
            pygame.draw.rect(screen, COLOR_MORALE, (px + 2, py + 9, morale_bar_width, 5))

def draw_game_state(screen, world, font, turn, winner_text, moves):
    """ Fills the screen and draws the grid, units, and any text. """
    screen.fill(COLOR_BLACK)
    draw_grid(screen)
    draw_units(screen, world)

    # Display Turn Number
    turn_text = font.render(f"Turn: {turn}", True, COLOR_WHITE)
    screen.blit(turn_text, (5, 5))

    # Display Winner Text
    if winner_text:
        win_font = pygame.font.Font(None, 60)
        text_surf = win_font.render(winner_text, True, COLOR_WHITE)
        text_rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        screen.blit(text_surf, text_rect)

    draw_move_arrows(screen, moves)

    pygame.display.flip()