import numpy as np
import gymnasium as gym
from gymnasium import spaces
import math

class CustomMountainCarEnv(gym.Env):
    def __init__(self):
        # --- 1. Define Constants (Physics) ---
        self.min_position = -1.2
        self.max_position = 0.6
        self.max_speed = 0.07
        self.goal_position = 0.5    # Standard goal position
        self.force = 0.001          # F in the formula
        self.gravity = 0.0025       # g in the formula
        
        # --- 2. Define Limits (Time) ---
        self.n_min = 50             # Minimum steps before allowed to win
        self.n_max = 200            # Maximum steps allowed (Timeout)
        self.current_step = 0

        # --- 3. Define Spaces ---
        # Action Space: 0=Left, 1=No-Op, 2=Right
        self.action_space = spaces.Discrete(3)

        # Observation Space: [Position, Velocity]
        # Low limits: [min_pos, -max_speed]
        # High limits: [max_pos, max_speed]
        low = np.array([self.min_position, -self.max_speed], dtype=np.float32)
        high = np.array([self.max_position, self.max_speed], dtype=np.float32)
        self.observation_space = spaces.Box(low=low, high=high, dtype=np.float32)

        # Initialize state
        self.state = None

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        
        # Task 4: Initialize car at starting position (-0.5) with zero velocity
        # We start at the bottom of the valley (-0.5)
        self.state = np.array([-0.5, 0.0], dtype=np.float32)
        
        self.current_step = 0
        return self.state, {}

    def step(self, action):
        # Unpack current state
        position, velocity = self.state
        self.current_step += 1

        # --- 3. Implement Transition Dynamics (The Physics Equations) ---
        
        # Formula: v_new = v_old + (action - 1) * F - g * cos(3 * x_old)
        # Note: (action - 1) converts inputs 0,1,2 into forces -1, 0, 1
        velocity += (action - 1) * self.force + math.cos(3 * position) * (-self.gravity)

        # Clip velocity so it doesn't go too fast (Physics constraint)
        velocity = np.clip(velocity, -self.max_speed, self.max_speed)

        # Update Position: x_new = x_old + v_new
        position += velocity

        # Clip position so it doesn't leave the map (-1.2 to 0.6)
        position = np.clip(position, self.min_position, self.max_position)

        # Special Case: If we hit the far left wall (-1.2), stop moving
        if position == self.min_position and velocity < 0:
            velocity = 0

        # Save new state
        self.state = np.array([position, velocity], dtype=np.float32)

        # --- 4. Reward Function ---
        # Reward is always -1 (Encourages finishing fast)
        reward = -1.0

        # --- 5. Termination Logic ---
        terminated = False
        truncated = False

        # Condition 1: Reached Goal AND minimum steps passed
        if position >= self.goal_position and self.current_step >= self.n_min:
            terminated = True
            # Optional: Start rejoicing, we made it!
        
        # Condition 2: Max steps reached (Timeout)
        if self.current_step >= self.n_max:
            truncated = True

        return self.state, reward, terminated, truncated, {}

# ===================== DEMONSTRATION =====================

# 1. Create the environment
env = CustomMountainCarEnv()

# 2. Reset
state, info = env.reset()
done = False

print(f"Start State: Position={state[0]:.4f}, Velocity={state[1]:.4f}")
print("-" * 50)
print(f"{'Step':<6} | {'Action':<10} | {'Position':<10} | {'Velocity':<10} | {'Reward':<6}")
print("-" * 50)

# 3. Run for one episode
while not done:
    # Select Random Action (0, 1, or 2)
    action = env.action_space.sample()
    
    # Map action number to text for printing
    action_map = {0: "Push Left", 1: "No Action", 2: "Push Right"}
    action_str = action_map[action]

    # Take Step
    next_state, reward, terminated, truncated, info = env.step(action)
    
    # Print details (Limiting to first 20 steps to keep output clean, feel free to remove limit)
    if env.current_step <= 20: 
        pos = next_state[0]
        vel = next_state[1]
        print(f"{env.current_step:<6} | {action_str:<10} | {pos:<10.4f} | {vel:<10.4f} | {reward:<6}")

    # Check if finished
    done = terminated or truncated

    if done:
        print("-" * 50)
        if terminated:
            print("SUCCESS: Reached the mountain top!")
        else:
            print(f"FAILED: Time limit reached ({env.n_max} steps).")

print(f"Final Position: {next_state[0]:.4f}")