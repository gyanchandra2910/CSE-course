import gymnasium as gym
from gymnasium import spaces
import numpy as np
import random
import matplotlib.pyplot as plt
import time

# ==========================================
# PART 1: Custom Environment Design
# ==========================================
class SmartDeliveryEnv(gym.Env):
    def __init__(self):
        super(SmartDeliveryEnv, self).__init__()
        
        # Grid Size 6x6
        self.grid_size = 6
        
        # Locations (Row, Col)
        self.agent_start = (0, 0)
        self.pickup_pos = (1, 4)    # P
        self.delivery_pos = (4, 1)  # D
        self.charging_pos = (2, 3)  # C
        
        # Obstacles (X) positions
        self.obstacles = [(1, 1), (2, 2), (3, 4), (4, 2)]

        # Actions: 0-Left, 1-Right, 2-Up, 3-Down, 4-Pick, 5-Charge, 6-Drop
        self.action_space = spaces.Discrete(7)
        
        # State Space: Grid(36) * Package(2) * Battery(2) = 144 states
        self.observation_space = spaces.Discrete(36 * 2 * 2)

        # Internal Constraints
        self.max_battery = 20
        self.low_battery_threshold = 5 
        
    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        self.agent_pos = self.agent_start
        self.package_picked = 0     # 0: Not picked, 1: Picked
        self.battery_level = self.max_battery 
        self.current_step = 0
        return self._get_state_index(), {}

    def step(self, action):
        self.current_step += 1
        reward = -1  # Default step penalty
        terminated = False
        truncated = False
        
        # Current Position
        r, c = self.agent_pos
        
        # --- MOVEMENT (0,1,2,3) ---
        if action < 4:
            # Calculate intended new position
            if action == 0:   # Left
                c = max(c - 1, 0)
            elif action == 1: # Right
                c = min(c + 1, self.grid_size - 1)
            elif action == 2: # Up
                r = max(r - 1, 0)
            elif action == 3: # Down
                r = min(r + 1, self.grid_size - 1)
            
            # Check Obstacle Collision
            if (r, c) in self.obstacles:
                reward = -5  # Hit obstacle penalty
                # Position update nahi hogi (bounce back)
            else:
                self.agent_pos = (r, c) # Valid move
                
            # Battery usage on movement
            self.battery_level -= 1

        # --- SPECIAL ACTIONS (4,5,6) ---
        elif action == 4: # Pick Package
            if self.agent_pos == self.pickup_pos and self.package_picked == 0:
                self.package_picked = 1
                reward = 10
            else:
                reward = -1 # Wrong pick attempt

        elif action == 5: # Recharge
            if self.agent_pos == self.charging_pos:
                self.battery_level = self.max_battery
                reward = 5
            else:
                reward = -1 # Not at charging station

        elif action == 6: # Drop Package
            if self.agent_pos == self.delivery_pos and self.package_picked == 1:
                reward = 50
                terminated = True # Mission Complete!
            else:
                reward = -10 # Wrong drop attempt

        # --- TERMINATION CONDITIONS ---
        if self.battery_level <= 0 and not terminated:
            reward = -20
            terminated = True # Battery Dead
            
        if self.current_step >= 100:
            truncated = True
            reward = -20 # Timeout

        return self._get_state_index(), reward, terminated, truncated, {}

    def _get_state_index(self):
        # Convert state (Pos, Pkg, Bat) into one integer number (0-143)
        r, c = self.agent_pos
        pos_idx = r * self.grid_size + c
        
        # Battery status: 1 if > 5 else 0
        batt_status = 1 if self.battery_level > self.low_battery_threshold else 0
        
        # Formula: (Pos * 4) + (Pkg * 2) + Batt
        return (pos_idx * 4) + (self.package_picked * 2) + batt_status

    # --- VISUALIZATION FUNCTION ---
    def render(self):
        # Create a text grid
        grid_vis = np.full((6, 6), ".", dtype=str)
        
        # Place fixed items
        r_p, c_p = self.pickup_pos
        grid_vis[r_p, c_p] = "P"
        
        r_d, c_d = self.delivery_pos
        grid_vis[r_d, c_d] = "D"
        
        r_c, c_c = self.charging_pos
        grid_vis[r_c, c_c] = "C"
        
        for (r, c) in self.obstacles:
            grid_vis[r, c] = "X"
            
        # Place Agent
        r_a, c_a = self.agent_pos
        grid_vis[r_a, c_a] = "A"
        
        print("\n--- Current Grid ---")
        for row in grid_vis:
            print(" ".join(row))
        print(f"Pkg: {self.package_picked} | Batt: {self.battery_level}")


# ==========================================
# PART 2: Q-Learning Training
# ==========================================

env = SmartDeliveryEnv()

# Hyperparameters (Provided in Assignment)
alpha = 0.1          # Learning Rate
gamma = 0.99         # Discount Factor
epsilon = 1.0        # Exploration Rate
epsilon_min = 0.01
epsilon_decay = 0.995
num_episodes = 600   # At least 500

# Q-Table Initialization
q_table = np.zeros((env.observation_space.n, env.action_space.n))
all_rewards = []

print("Training started... (Please wait)")

for episode in range(num_episodes):
    state, _ = env.reset()
    total_reward = 0
    done = False
    
    while not done:
        # Epsilon-Greedy Strategy
        if random.uniform(0, 1) < epsilon:
            action = env.action_space.sample() # Explore
        else:
            action = np.argmax(q_table[state]) # Exploit

        next_state, reward, terminated, truncated, _ = env.step(action)
        
        # Q-Learning Formula
        old_q = q_table[state, action]
        next_max = np.max(q_table[next_state])
        
        new_q = old_q + alpha * (reward + gamma * next_max - old_q)
        q_table[state, action] = new_q
        
        state = next_state
        total_reward += reward
        done = terminated or truncated

    # Decay Epsilon
    epsilon = max(epsilon_min, epsilon * epsilon_decay)
    all_rewards.append(total_reward)

print("Training Finished!")

# Plotting the Graph (Task 5)
plt.figure(figsize=(10, 5))
plt.plot(all_rewards)
plt.title('Episode vs Total Reward')
plt.xlabel('Episodes')
plt.ylabel('Reward')
plt.show()

# ==========================================
# PART 3: Visual Test of Learned Policy
# ==========================================

print("\n\n=== DEMONSTRATION OF TRAINED AGENT ===")
print("Ab hum trained agent ko chalta hua dekhenge...")
input("Press Enter to start visualization...")

state, _ = env.reset()
done = False
steps = 0
total_score = 0
action_names = ["Left", "Right", "Up", "Down", "PICK", "CHARGE", "DROP"]

# Initial State Print
env.render()

while not done:
    # Select best action from Q-Table
    action = np.argmax(q_table[state])
    
    print(f"\nStep {steps}: Agent chose -> {action_names[action]}")
    
    state, reward, terminated, truncated, _ = env.step(action)
    total_score += reward
    steps += 1
    
    # Show Grid
    env.render()
    print(f"Reward: {reward}")
    
    # Small pause so you can see it moving
    # time.sleep(0.5) 
    
    done = terminated or truncated

print(f"\nFinal Score: {total_score}")
if total_score > 0:
    print("RESULT: SUCCESS! (Delivery Complete)")
else:
    print("RESULT: FAILED.")