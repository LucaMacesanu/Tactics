# main.py
# This file runs the game.
# It imports from game_logic and visualization to create the game 
# and run the main loop.

import pygame
import sys

# Import our custom modules
from game_logic import GameWorld, SimpleDumbAI, TacticalAI, SolidLineAI, GRID_WIDTH, GRID_HEIGHT
from visualization import (
    draw_game_state, SCREEN_WIDTH, SCREEN_HEIGHT, 
    TURN_DELAY_MS, COLOR_WHITE
)

def run_game():
    """ Main entry point to initialize and run the game simulation. """
    
    # 1. Setup World and AIs
    world = GameWorld(GRID_WIDTH, GRID_HEIGHT)
    # dumb_ai = SimpleDumbAI(world, 'player1') # 'player1' is RED
    dumb_ai = SolidLineAI(world, 'player1') # 'player1' is RED
    smart_ai = TacticalAI(world, 'ai')       # 'ai' is BLUE
    
    # --- Set up the "Dumb AI" (Player 1) formation ---
    # for i in range(5):
    #     world.add_unit('player1', 'infantry', 7 + i, 11)
    # world.add_unit('player1', 'archer', 8, 12, is_general=True)
    # world.add_unit('player1', 'archer', 10, 12)
    for i in range(4):
        world.add_unit('player1', 'infantry', 8 + i, 11)
    world.add_unit('player1', 'cavalry', 5, 12)
    world.add_unit('player1', 'cavalry', 14, 12)
    world.add_unit('player1', 'archer', 9, 12, is_general=True)

    # --- Set up *YOUR* "Smart AI" (AI) formation ---
    # for i in range(5):
    #     world.add_unit('ai', 'infantry', 7 + i, 3)
    # world.add_unit('ai', 'archer', 8, 2, is_general=True)
    # world.add_unit('ai', 'archer', 10, 2)
    for i in range(4):
        world.add_unit('ai', 'infantry', 8 + i, 2)
    world.add_unit('ai', 'cavalry', 5, 2)
    world.add_unit('ai', 'cavalry', 14, 2)
    world.add_unit('ai', 'archer', 9, 1, is_general=True)

    # 2. Pygame Setup
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("Tactical AI Viewer")
    clock = pygame.time.Clock()
    font = pygame.font.Font(None, 30)

    # 3. Run Simulation
    running = True
    turn = 0
    game_over = False
    winner_text = ""
    last_turn_time = 0 # Time at which the last turn was processed

    while running:
        # --- Event Handling (Allows you to close the window) ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
        
        current_time = pygame.time.get_ticks()
        
        # --- Game Logic Update ---
        # Only process a new turn if the game is not over AND
        # enough time has passed since the last turn.
        if not game_over and (current_time - last_turn_time > TURN_DELAY_MS):
            last_turn_time = current_time
            turn += 1
            print(f"\n==================== TURN {turn} ====================")
            world.clear_turn_moves()
            # --- Smart AI Turn ---
            smart_ai.take_turn()
            if not dumb_ai.get_my_units():
                game_over = True
                winner_text = "TACTICAL AI (Blue) WINS!"
            
            # --- Dumb AI Turn ---
            if not game_over:
                dumb_ai.take_turn()
                if not smart_ai.get_my_units():
                    game_over = True
                    winner_text = "DUMB AI (Red) WINS!"

            if turn >= 50 and not game_over:
                game_over = True
                winner_text = "DRAW (Turn Limit Reached)"
            
            if game_over:
                print(f"\n*** {winner_text} ***")

        # --- Drawing ---
        # This runs every frame, regardless of game logic
        draw_game_state(screen, world, font, turn, winner_text, world.moves_this_turn)
        
        # Limit the loop to 60 FPS
        clock.tick(60)
        
    pygame.quit()
    sys.exit()

# --- Run the game ---
if __name__ == "__main__":
    run_game()