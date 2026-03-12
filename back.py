from backend import FloorPlanGenerator
from pathlib import Path

# Initialize the generator
generator = FloorPlanGenerator()

# Paths to input and output
boundary_path = "path/to/your/boundary.png"  # Replace with your boundary image path
output_path = "output_floor_plan.png"

# Text description
prompt = "A two-bedroom apartment with a large living room connected to the kitchen, one bathroom, and a balcony"

# Generate the floor plan
floor_plan = generator.generate(boundary_path, prompt)

# Save the result
floor_plan.save(output_path)
print(f"Floor plan saved to {output_path}")