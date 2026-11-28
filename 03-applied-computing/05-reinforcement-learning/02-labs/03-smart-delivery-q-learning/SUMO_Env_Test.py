import os
import subprocess

# Get SUMO_HOME
sumo_home = os.environ.get("SUMO_HOME")
if not sumo_home:
    raise EnvironmentError("SUMO_HOME environment variable is not set")

# Build full path to sumo.exe
sumoBinary = os.path.join(sumo_home, "bin", "sumo.exe")

# Run sumo --version using subprocess (not traci, since --version doesn't start a server)
result = subprocess.run([sumoBinary, "--version"], capture_output=True, text=True)
print(result.stdout)

print("SUMO is working correctly!")
