import numpy as np
import gymnasium as gym
from gymnasium import spaces
import matplotlib.pyplot as plt

class ModifiedFrozenLake(gym.Env):
    def __init__(self):
        # 1. Define the Grid Layout
        # S: Start, F: Frozen (Safe), H: Hole, G: Goal
        self.layout = [
            ["S", "F", "F", "F"],
            ["F", "H", "F", "H"],
            ["F", "F", "F", "H"],
            ["H", "F", "F", "G"]
        ]
        self.rows = len(self.layout)
        self.cols = len(self.layout[0])

        # 2. Action Space: 0-Left, 1-Down, 2-Right, 3-Up
        self.action_space = spaces.Discrete(4)
        
        # Observation Space: Flattened index (row * cols + col)
        self.observation_space = spaces.Discrete(self.rows * self.cols)

        # 3. Parameters
        self.max_steps = 50        # Nmax
        self.slip_prob = 0.2       # Probability of slipping
        self.current_step = 0
        self.state = (0, 0)        # Start at (0,0)

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.state = (0, 0)        # Reset to Top-Left
        self.current_step = 0      # Reset Step Counter
        return self._get_obs_index(), {}

    def step(self, action):
        # Increment step counter
        self.current_step += 1
        
        # --- STOCHASTIC LOGIC (SLIPPERY ICE) ---
        # Generate a random number between 0 and 1
        if np.random.random() < self.slip_prob:
            # If we slip, the action becomes random!
            actual_action = self.action_space.sample()
        else:
            # Otherwise, we do what we intended
            actual_action = action
            
        # --- MOVEMENT LOGIC ---
        row, col = self.state
        
        if actual_action == 0:   # Left
            col = max(col - 1, 0)
        elif actual_action == 1: # Down
            row = min(row + 1, self.rows - 1)
        elif actual_action == 2: # Right
            col = min(col + 1, self.cols - 1)
        elif actual_action == 3: # Up
            row = max(row - 1, 0)

        # Update state
        self.state = (row, col)
        
        # --- REWARD LOGIC ---
        # Get the type of the new cell (S, F, H, or G)
        cell_type = self.layout[row][col]
        
        if cell_type == "G":
            reward = 1.0       # Reached Goal
            terminated = True
        elif cell_type == "H":
            reward = -2.0      # Fell in Hole
            terminated = True
        else:
            reward = -0.1      # Just a step (Living Penalty)
            terminated = False
            
        # --- TERMINATION CONDITIONS ---
        # Check if we exceeded max steps
        truncated = False
        if self.current_step >= self.max_steps:
            truncated = True

        return self._get_obs_index(), reward, terminated, truncated, {}

    def _get_obs_index(self):
        # Convert (row, col) to a single number
        return self.state[0] * self.cols + self.state[1]

    def render(self):
        # Simple text visualization
        print(f"--- Step {self.current_step} ---")
        for r in range(self.rows):
            row_str = ""
            for c in range(self.cols):
                if (r, c) == self.state:
                    row_str += "A " # Agent
                else:
                    row_str += self.layout[r][c] + " "
            print(row_str)
        print("\n")

# ===================== TASK IMPLEMENTATION =====================

# 1. Setup
# ===================== TASK IMPLEMENTATION =====================

# 1. Setup
env = ModifiedFrozenLake()
total_episodes = 100
all_rewards = []

print("Starting Simulation...")

# 2. Run 100 Episodes
for episode in range(total_episodes):
    state, info = env.reset()
    episode_reward = 0
    done = False
    
    # CHANGE: We now print details for the first 10 episodes (0 to 9)
    should_print = episode < 10

    if should_print:
        print(f"\n{'='*20} EPISODE {episode+1} START {'='*20}")
        env.render()

    while not done:
        # Random Policy: Select random action
        action = env.action_space.sample()
        
        # Take step
        next_state, reward, terminated, truncated, info = env.step(action)
        
        # Accumulate reward
        episode_reward += reward
        
        # Visualization for the first 10 episodes
        if should_print:
            action_names = ["Left", "Down", "Right", "Up"]
            print(f"Action Selected: {action_names[action]}")
            print(f"Reward Received: {reward}")
            env.render()
        
        # Update loop condition
        done = terminated or truncated
        
        if done and should_print:
            print(f"--- Episode {episode+1} Finished. Total Reward: {episode_reward} ---")

    all_rewards.append(episode_reward)

# 3. Plotting the Graph
plt.figure(figsize=(10, 5))
plt.plot(all_rewards, marker='o', linestyle='-', color='b', alpha=0.6)
plt.title('Total Reward vs Episode Number (Random Policy)')
plt.xlabel('Episode')
plt.ylabel('Total Reward')
plt.grid(True)

# Add reference lines
plt.axhline(y=1, color='g', linestyle='--', label='Goal (+1)')
plt.axhline(y=-2, color='r', linestyle='--', label='Hole (-2)')
plt.legend()
plt.show()

# 4. Final Analysis Output
avg_reward = sum(all_rewards) / total_episodes
print(f"\nSimulation Complete.")
print(f"Average Reward over {total_episodes} episodes: {avg_reward:.2f}")