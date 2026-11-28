import numpy as np
import matplotlib.pyplot as plt
import random

# ==============================================================================
# CLASS: Stochastic Windy Grid World (Part A)
# ==============================================================================
class StochasticWindyGrid:
    def __init__(self, reward_type='shaped'):
        self.rows = 6
        self.cols = 6
        self.reward_type = reward_type  # 'sparse' or 'shaped'
        
        # Define Fixed Positions
        self.start_pos = (0, 0)
        self.goal_pos = (5, 5)
        
        # Define Obstacles (Fixed positions)
        self.obstacles = [(2, 2), (3, 2), (2, 4), (4, 4)]
        
        self.reset()

    def reset(self):
        """Resets the agent to the start position."""
        self.agent_pos = self.start_pos
        return self._get_state()

    def _get_state(self):
        """Encodes 2D position (row, col) into a single integer (0-35)."""
        row, col = self.agent_pos
        return row * self.cols + col

    def step(self, action):
        """
        Executes one step in the environment.
        Actions: 0: Left, 1: Right, 2: Up, 3: Down
        """
        r, c = self.agent_pos
        
        # 1. Deterministic Movement (Intended Action)
        new_r, new_c = r, c
        if action == 0:   # Left
            new_c = max(c - 1, 0)
        elif action == 1: # Right
            new_c = min(c + 1, self.cols - 1)
        elif action == 2: # Up
            new_r = max(r - 1, 0)
        elif action == 3: # Down
            new_r = min(r + 1, self.rows - 1)

        # Check for Obstacle Collision (Bounce back logic)
        hit_obstacle = False
        if (new_r, new_c) in self.obstacles:
            hit_obstacle = True
            new_r, new_c = r, c  # Bounce back to previous spot

        # 2. Apply Wind Dynamics (Stochastic)
        # Columns 2,3 (Strength 1) and Columns 4,5 (Strength 2)
        wind_strength = 0
        if new_c in [2, 3]:
            wind_strength = 1
        elif new_c in [4, 5]:
            wind_strength = 2
        
        # Apply wind with probability p = 0.8
        if wind_strength > 0 and random.random() < 0.8:
            # Wind pushes UP (Row index decreases)
            new_r = max(new_r - wind_strength, 0)
            
            # Check obstacle again after wind push
            if (new_r, new_c) in self.obstacles:
                hit_obstacle = True
                # If wind pushes into obstacle, stay at previous safe spot
                new_r = r 
                new_c = c

        # Update Agent Position
        self.agent_pos = (new_r, new_c)
        
        # 3. Calculate Reward
        reward = 0
        done = False
        
        # Check Goal
        if self.agent_pos == self.goal_pos:
            reward = 50
            done = True
        else:
            if self.reward_type == 'sparse':
                reward = 0  # 0 for everything else
            elif self.reward_type == 'shaped':
                reward = -1 # Step penalty
                if hit_obstacle:
                    reward -= 5 # Extra penalty for hitting obstacle

        return self._get_state(), reward, done

# ==============================================================================
# Q-LEARNING TRAINING FUNCTION
# ==============================================================================
def train_agent(reward_type):
    env = StochasticWindyGrid(reward_type=reward_type)
    
    # Hyperparameters
    alpha = 0.1          # Learning Rate
    gamma = 0.99         # Discount Factor
    epsilon = 1.0        # Exploration Rate
    epsilon_min = 0.01
    epsilon_decay = 0.995
    episodes = 1000
    max_steps_per_episode = 500 # <--- FIX: Prevents infinite loop
    
    # Q-Table: 36 States x 4 Actions
    q_table = np.zeros((36, 4))
    
    rewards_history = []
    
    for ep in range(episodes):
        state = env.reset()
        total_reward = 0
        done = False
        steps = 0
        
        while not done and steps < max_steps_per_episode:
            # Epsilon-Greedy Action Selection
            if random.random() < epsilon:
                action = random.randint(0, 3)
            else:
                action = np.argmax(q_table[state])
            
            # Take Step
            next_state, reward, done = env.step(action)
            
            # Q-Learning Update Rule
            old_value = q_table[state, action]
            next_max = np.max(q_table[next_state])
            
            # Q(s,a) = Q(s,a) + alpha * (r + gamma * maxQ(s',a') - Q(s,a))
            new_value = old_value + alpha * (reward + gamma * next_max - old_value)
            q_table[state, action] = new_value
            
            state = next_state
            total_reward += reward
            steps += 1
            
        # Decay Epsilon
        if epsilon > epsilon_min:
            epsilon *= epsilon_decay
            
        rewards_history.append(total_reward)
        
    return rewards_history

# ==============================================================================
# MAIN EXECUTION
# ==============================================================================
if __name__ == "__main__":
    print("Starting Training for Part A...")
    
    # 1. Train with Sparse Reward
    print("Training Sparse Reward Agent... (This might take a moment)")
    sparse_rewards = train_agent('sparse')
    
    # 2. Train with Shaped Reward
    print("Training Shaped Reward Agent...")
    shaped_rewards = train_agent('shaped')
    
    # 3. Plotting
    plt.figure(figsize=(12, 6))
    
    # Helper for Moving Average
    def moving_average(data, window_size=50):
        return np.convolve(data, np.ones(window_size)/window_size, mode='valid')

    # Plot Raw Data (Light)
    plt.plot(sparse_rewards, alpha=0.3, color='blue', label='Sparse (Raw)')
    plt.plot(shaped_rewards, alpha=0.3, color='orange', label='Shaped (Raw)')
    
    # Plot Trend Lines (Bold)
    plt.plot(moving_average(sparse_rewards), color='blue', linewidth=2, label='Sparse (Trend)')
    plt.plot(moving_average(shaped_rewards), color='orange', linewidth=2, label='Shaped (Trend)')
    
    plt.title("Part A: Sparse vs Shaped Reward in Stochastic Wind")
    plt.xlabel("Episodes")
    plt.ylabel("Total Reward")
    plt.legend()
    plt.grid(True)
    
    print("Part A Complete. Showing Plot...")
    plt.show()