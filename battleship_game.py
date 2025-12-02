import random
import sys
from phe import paillier


class Ship:
    """Represents a ship with its size, positions, and hit tracking."""
    
    def __init__(self, name, size):
        self.name = name
        self.size = size
        self.positions = []  # List of (row, col) tuples
        self.hits = set()  # Set of positions that have been hit
    
    def is_sunk(self):
        """Check if all positions of the ship have been hit."""
        return len(self.hits) == self.size
    
    def add_position(self, row, col):
        """Add a position to the ship."""
        self.positions.append((row, col))
    
    def hit(self, row, col):
        """Mark a position as hit."""
        if (row, col) in self. positions:
            self.hits. add((row, col))
            return True
        return False


class Board:
    """Represents a 10x10 Battleship board."""
    
    def __init__(self):
        # 0 = empty, 1 = ship, -1 = miss, 2 = hit
        self.grid = [[0 for _ in range(10)] for _ in range(10)]
        self.ships = []
        self.encrypted_grid = None
    
    def place_ship(self, ship, start_row, start_col, orientation):
        """
        Place a ship on the board. 
        orientation: 'H' for horizontal, 'V' for vertical
        Returns True if placement is successful, False otherwise.
        """
        positions = []
        
        # Calculate all positions the ship would occupy
        if orientation == 'H':
            if start_col + ship.size > 10:
                return False
            positions = [(start_row, start_col + i) for i in range(ship.size)]
        else:  # 'V'
            if start_row + ship.size > 10:
                return False
            positions = [(start_row + i, start_col) for i in range(ship.size)]
        
        # Check if all positions are empty
        for row, col in positions:
            if self.grid[row][col] != 0:
                return False
        
        # Place the ship
        for row, col in positions:
            self.grid[row][col] = 1
            ship.add_position(row, col)
        
        self.ships.append(ship)
        return True
    
    def encrypt_board(self, public_key):
        """Encrypt the entire board using Paillier encryption."""
        self.encrypted_grid = []
        for row in self.grid:
            encrypted_row = [public_key.encrypt(cell) for cell in row]
            self.encrypted_grid.append(encrypted_row)
    
    def all_ships_sunk(self):
        """Check if all ships on this board are sunk."""
        return all(ship.is_sunk() for ship in self.ships)
    
    def display(self, hide_ships=False):
        """Display the board.  If hide_ships=True, don't show ship positions."""
        print("    0 1 2 3 4 5 6 7 8 9")
        print("  +---------------------+")
        for i, row in enumerate(self.grid):
            print(f"{i} | ", end="")
            for cell in row:
                if cell == 0:
                    print("~ ", end="")  # Water
                elif cell == 1:
                    if hide_ships:
                        print("~ ", end="")  # Hide ship
                    else:
                        print("S ", end="")  # Ship
                elif cell == -1:
                    print("O ", end="")  # Miss
                elif cell == 2:
                    print("X ", end="")  # Hit
            print("|")
        print("  +---------------------+")


class Player:
    """Represents a player with their own board and tracking board."""
    
    def __init__(self, name):
        self.name = name
        self. board = Board()
        self. tracking_board = Board()  # Track guesses against opponent
        self.public_key = None
        self. private_key = None
    
    def generate_keys(self):
        """Generate Paillier keypair for this player."""
        print(f"[{self.name}] Generating Paillier keypair...")
        self.public_key, self.private_key = paillier.generate_paillier_keypair()
    
    def setup_board(self):
        """Set up the player's board with ships."""
        ship_types = [
            ("Carrier", 5),
            ("Battleship", 4),
            ("Cruiser", 3),
            ("Submarine", 2),
            ("Destroyer", 2)
        ]
        
        print(f"\n{'='*50}")
        print(f"{self.name}'s Ship Placement")
        print(f"{'='*50}")
        
        for ship_name, ship_size in ship_types:
            placed = False
            while not placed:
                print(f"\nCurrent Board:")
                self.board. display(hide_ships=False)
                
                print(f"\nPlacing {ship_name} (size: {ship_size})")
                try:
                    row = int(input(f"  Enter starting row (0-9): "))
                    col = int(input(f"  Enter starting column (0-9): "))
                    orientation = input(f"  Enter orientation (H for horizontal, V for vertical): "). upper()
                    
                    if orientation not in ['H', 'V']:
                        print("  !  Invalid orientation. Use 'H' or 'V'.")
                        continue
                    
                    if row < 0 or row > 9 or col < 0 or col > 9:
                        print("  !  Coordinates must be between 0 and 9.")
                        continue
                    
                    ship = Ship(ship_name, ship_size)
                    if self.board.place_ship(ship, row, col, orientation):
                        print(f"  ✓ {ship_name} placed successfully!")
                        placed = True
                    else:
                        print("  !  Invalid placement.  Ship doesn't fit or overlaps with another ship.")
                
                except ValueError:
                    print("  ! Invalid input. Please enter numbers.")
                except KeyboardInterrupt:
                    print("\nSetup cancelled.")
                    sys. exit()
        
        print(f"\n✓ All ships placed for {self.name}!")
        print("Final Board:")
        self.board. display(hide_ships=False)
        
        # Encrypt the board
        print(f"\n[{self.name}] Encrypting board...")
        self.board.encrypt_board(self.public_key)
    
    def make_guess(self):
        """Make a guess at opponent's board."""
        while True:
            try:
                print(f"\n{self.name}'s Tracking Board (Your guesses):")
                self.tracking_board.display(hide_ships=True)
                
                row = int(input(f"\n[{self.name}] Enter row to attack (0-9): "))
                col = int(input(f"[{self.name}] Enter column to attack (0-9): "))
                
                if row < 0 or row > 9 or col < 0 or col > 9:
                    print("  ! Coordinates must be between 0 and 9.")
                    continue
                
                # Check if already guessed
                if self.tracking_board.grid[row][col] != 0:
                    print("  ! You already guessed this position!")
                    continue
                
                return row, col
            
            except ValueError:
                print("  ! Invalid input. Please enter numbers.")
            except KeyboardInterrupt:
                print("\nGame cancelled.")
                sys.exit()
    
    def process_guess(self, row, col):
        """
        Process a guess against this player's board using homomorphic encryption.
        Returns 'HIT' or 'MISS' and the ship name if a ship was hit.
        """
        # Get encrypted cell value
        encrypted_cell = self.board.encrypted_grid[row][col]
        
        # Apply blinding factor (critical for security)
        blinding_factor = random.randint(1, 999999)
        encrypted_result = encrypted_cell * blinding_factor
        
        # Decrypt the result
        decrypted_val = self.private_key.decrypt(encrypted_result)
        
        if decrypted_val == 0:
            # Miss (empty cell: 0 * blinding = 0)
            self.board.grid[row][col] = -1
            return 'MISS', None
        else:
            # Hit (ship cell: 1 * blinding = non-zero noise)
            self.board.grid[row][col] = 2
            
            # Find which ship was hit
            hit_ship = None
            for ship in self.board.ships:
                if ship.hit(row, col):
                    hit_ship = ship
                    break
            
            return 'HIT', hit_ship
    
    def update_tracking(self, row, col, result):
        """Update the tracking board based on the result."""
        if result == 'HIT':
            self.tracking_board.grid[row][col] = 2
        else:
            self.tracking_board. grid[row][col] = -1


class BattleshipGame:
    """Main game controller."""
    
    def __init__(self):
        self.player1 = Player("Alice")
        self.player2 = Player("Bob")
        self.current_player = None
        self.opponent = None
        self.turn_count = 0
    
    def setup(self):
        """Set up the game - generate keys and place ships."""
        print("=============================================")
        print("   HOMOMORPHIC BATTLESHIP - FULL GAME")
        print("=============================================\n")
        
        # Generate keys for both players
        self.player1.generate_keys()
        self.player2.generate_keys()
        
        # Both players set up their boards
        self.player1.setup_board()
        input("\nPress Enter when ready for Bob's setup...")
        print("\n" * 50)  # Clear screen
        
        self.player2.setup_board()
        input("\nPress Enter to start the game...")
        print("\n" * 50)  # Clear screen
        
        # Alice goes first
        self.current_player = self.player1
        self.opponent = self.player2
    
    def switch_turns(self):
        """Switch between players."""
        self.current_player, self.opponent = self.opponent, self.current_player
    
    def play_turn(self):
        """Play one turn of the game."""
        self.turn_count += 1
        print(f"\n{'='*50}")
        print(f"Turn {self.turn_count} - {self.current_player. name}'s Turn")
        print(f"{'='*50}")
        
        # Current player makes a guess
        row, col = self.current_player.make_guess()
        
        # Opponent processes the guess using homomorphic encryption
        print(f"\n[Network] Computing encrypted result with blinding...")
        result, hit_ship = self.opponent.process_guess(row, col)
        
        # Announce result
        print(f"\n[{self.opponent.name} Decrypts] ", end="")
        if result == 'HIT':
            print(f"*** HIT at ({row}, {col})! ***")
            if hit_ship and hit_ship.is_sunk():
                print(f"🚢 {self.opponent.name}'s {hit_ship.name} has been SUNK!")
        else:
            print(f"--- MISS at ({row}, {col}) ---")
        
        # Update tracking board
        self.current_player.update_tracking(row, col, result)
        
        # Check win condition
        if self.opponent.board.all_ships_sunk():
            return True  # Game over
        
        input(f"\nPress Enter to end {self.current_player.name}'s turn...")
        print("\n" * 50)  # Clear screen
        return False  # Game continues
    
    def play(self):
        """Main game loop."""
        self.setup()
        
        game_over = False
        while not game_over:
            game_over = self.play_turn()
            if not game_over:
                self.switch_turns()
        
        # Display winner
        print(f"\n{'='*50}")
        print(f"🏆 GAME OVER! 🏆")
        print(f"{'='*50}")
        print(f"\n🎉 {self.current_player.name} WINS! 🎉")
        print(f"\nTotal turns: {self.turn_count}")
        print(f"Average turns per player: {self.turn_count / 2:. 1f}")
        
        # Show final boards
        print(f"\n{self.player1.name}'s Final Board:")
        self.player1.board.display(hide_ships=False)
        print(f"\n{self.player2.name}'s Final Board:")
        self.player2.board.display(hide_ships=False)


def main():
    try:
        game = BattleshipGame()
        game.play()
    except KeyboardInterrupt:
        print("\n\nGame exited.")
        sys.exit()


if __name__ == "__main__":
    main()
