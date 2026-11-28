import numpy as np
import matplotlib.pyplot as plt
import random

# ==============================================================================
# CLASS: Adaptive Energy Grid (Part B)
# ==============================================================================
class AdaptiveEnergyGrid:
    def __init__(self):
        self.rows = 6
        self.cols = 6
        
        self.start_pos = (0, 0)
        self.goal_pos = (5, 5)
        self.obstacles = [(2, 2), (3, 2), (2, 4), (4, 4)]
        
        # Energy Constraints
        self.max_energy = 20
        
        self.reset()

    def reset(self):
        self.agent_pos = self.start_pos
        self.energy = self.max_energy
        return self._get_state()

    def _get_state(self):
        """Encodes state. Note: For optimal Energy learning, Energy SHOULD 
        be in the state, but assignment says 'State Space = 36'. 
        We will stick to position-only state as per instructions, 
        but this makes energy management harder for the agent (POMDP)."""
        row, col = self.agent_pos
        return row * self.cols + col

    def calculate_manhattan_reward(self):
        """Part B: Distance Based Reward"""
        r, c = self.agent_pos
        g_r, g_c = self.goal_pos
        distance = abs(r - g_r) + abs(c - g_c)
        return -0.1 * distance

    def step(self, action, episode_num):
        """
        Action execution with Adaptive Wind and Energy costs.
        """
        r, c = self.agent_pos
        
        # 1. Determine Wind Probability based on Episode (Non-Stationary)
        wind_prob = 0.0
        if episode_num <= 300:
            wind_prob = 0.6
        elif episode_num <= 700:
            wind_prob = 0.8
        else:
            wind_prob = 0.9
            
        # 2. Movement Logic
        new_r, new_c = r, c
        if action == 0: new_c = max(c - 1, 0)      # Left
        elif action == 1: new_c = min(c + 1, self.cols - 1) # Right
        elif action == 2: new_r = max(r - 1, 0)    # Up
        elif action == 3: new_r = min(r + 1, self.rows - 1) # Down
        
        # Energy Cost for Move
        self.energy -= 1
        
        # 3. Apply Wind
        wind_strength = 0
        if new_c in [2, 3]: wind_strength = 1
        elif new_c in [4, 5]: wind_strength = 2
        
        wind_hit = False
        if wind_strength > 0 and random.random() < wind_prob:
            wind_hit = True
            new_r = max(new_r - wind_strength, 0)
            # Extra Energy Cost for fighting/being pushed by wind
            self.energy -= 1 

        # Obstacle Check
        if (new_r, new_c) in self.obstacles:
            new_r, new_c = r, c # Bounce back

        self.agent_pos = (new_r, new_c)
        
        # 4. Check Termination & Reward
        done = False
        reward = 0
        
        # A. Goal Reached
        if self.agent_pos == self.goal_pos:
            reward = 50
            done = True
        # B. Out of Energy
        elif self.energy <= 0:
            reward = -20 # Penalty for dying
            done = True
        # C. Standard Step
        else:
            # Distance Based Reward (Part B Requirement)
            reward = self.calculate_manhattan_reward()

        return self._get_state(), reward, done, self.energy

# ==============================================================================
# MAIN TRAINING LOOP
# ==============================================================================
if __name__ == "__main__":
    env = AdaptiveEnergyGrid()
    
    # Parameters
    alpha = 0.1
    gamma = 0.99
    epsilon = 1.0
    epsilon_min = 0.01
    epsilon_decay = 0.995
    episodes = 1000
    
    q_table = np.zeros((36, 4))
    
    reward_history = []
    energy_history = []
    
    print("Starting Training for Part B (Adaptive Wind + Energy)...")
    
    for ep in range(1, episodes + 1): # 1 to 1000
        state = env.reset()
        total_reward = 0
        done = False
        
        while not done:
            if random.random() < epsilon:
                action = random.randint(0, 3)
            else:
                action = np.argmax(q_table[state])
            
            # Note: passing 'ep' to step for Adaptive Wind
            next_state, reward, done, current_energy = env.step(action, ep)
            
            old_val = q_table[state, action]
            next_max = np.max(q_table[next_state])
            
            q_table[state, action] = old_val + alpha * (reward + gamma * next_max - old_val)
            
            state = next_state
            total_reward += reward
            
        # Decay Epsilon
        if epsilon > epsilon_min:
            epsilon *= epsilon_decay
            
        reward_history.append(total_reward)
        energy_history.append(current_energy) # Track remaining energy

    # ==========================================================================
    # PLOTTING PART B
    # ==========================================================================
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 10))
    
    # Plot 1: Reward vs Episode
    def moving_average(data, window_size=50):
        return np.convolve(data, np.ones(window_size)/window_size, mode='valid')

    ax1.plot(reward_history, alpha=0.3, color='green')
    ax1.plot(moving_average(reward_history), color='green', linewidth=2, label='Trend')
    
    # Add vertical lines for Wind Change
    ax1.axvline(x=300, color='r', linestyle='--', label='Wind p=0.8')
    ax1.axvline(x=700, color='r', linestyle='--', label='Wind p=0.9')
    
    ax1.set_title("Part B: Reward Convergence with Adaptive Wind")
    ax1.set_xlabel("Episodes")
    ax1.set_ylabel("Total Reward")
    ax1.legend()
    ax1.grid(True)

    # Plot 2: Remaining Energy vs Episode
    ax2.plot(energy_history, alpha=0.3, color='purple')
    ax2.plot(moving_average(energy_history), color='purple', linewidth=2, label='Energy Trend')
    ax2.axhline(y=0, color='red', linestyle='-', label='Empty')
    
    ax2.set_title("Part B: Final Energy Levels per Episode")
    ax2.set_xlabel("Episodes")
    ax2.set_ylabel("Remaining Energy (Start=20)")
    ax2.legend()
    ax2.grid(True)
    
    plt.tight_layout()
    plt.show()
    
    print("Part B Complete.")