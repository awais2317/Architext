import os
import cv2
import numpy as np
import trimesh
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans


class FloorPlanTo3D:
    def __init__(self, wall_height=0.5, wall_thickness=0.05, floor_thickness=0.1, min_room_area=50):
        self.wall_height = wall_height
        self.wall_thickness = wall_thickness
        self.floor_thickness = floor_thickness
        self.min_room_area = min_room_area

        self.rooms = []
        self.walls = []
        self.original_image = None
        self.processed_image = None
        self.height = 0
        self.width = 0

    def load_image(self, image_path):
        self.original_image = cv2.imread(image_path)
        if self.original_image is None:
            raise ValueError(f"Could not load image from {image_path}")

        self.original_image = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
        self.height, self.width = self.original_image.shape[:2]
        self.processed_image = self.original_image.copy()
        return self.processed_image

    def detect_rooms(self, num_colors=8):
        img = self.processed_image.copy()
        pixels = img.reshape(-1, 3)

        kmeans = KMeans(n_clusters=num_colors, n_init=10)
        kmeans.fit(pixels)
        colors = kmeans.cluster_centers_.astype(int)
        segmented_img = colors[kmeans.labels_].reshape(img.shape)

        for i, color in enumerate(colors):
            if np.mean(color) < 30:  # Skip very dark colors (likely walls)
                continue
            mask = np.all(np.isclose(segmented_img, color, atol=5), axis=2)
            kernel = np.ones((5, 5), np.uint8)
            mask = cv2.morphologyEx(mask.astype(np.uint8) * 255, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(mask)

            for j in range(1, num_labels):
                area = stats[j, cv2.CC_STAT_AREA]
                if area < self.min_room_area:
                    continue

                room_mask = (labels == j).astype(np.uint8) * 255
                contours, _ = cv2.findContours(room_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

                if len(contours) > 0:
                    contour = max(contours, key=cv2.contourArea)
                    epsilon = 0.01 * cv2.arcLength(contour, True)
                    approx = cv2.approxPolyDP(contour, epsilon, True)
                    M = cv2.moments(contour)
                    cx, cy = (int(M["m10"] / M["m00"]), int(M["m01"] / M["m00"])) if M["m00"] != 0 else (0, 0)
                    room = {
                        'id': f'room_{i}_{j}',
                        'color': color.tolist(),
                        'contour': approx.reshape(-1, 2).tolist(),
                        'centroid': [cx, cy],
                        'area': area
                    }
                    self.rooms.append(room)
        return self.rooms

    def extract_walls_from_rooms(self):
        """Extract walls directly from room contours - a more reliable method"""
        # Clear any existing walls
        self.walls = []
        wall_segments = []
        
        # Dictionary to track segments we've already added
        added_segments = {}
        
        # Process all room contours
        for room in self.rooms:
            contour = room['contour']
            # Create wall segments from adjacent points
            for i in range(len(contour)):
                start = tuple(contour[i])
                end = tuple(contour[(i + 1) % len(contour)])
                
                # Skip very short segments
                length = np.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2)
                if length < 10:  # Skip very short walls (increased threshold)
                    continue
                
                # Create a unique key for this segment (with some tolerance for similar points)
                segment_key = self._create_segment_key(
                    self._round_point(start, tolerance=5), 
                    self._round_point(end, tolerance=5)
                )
                
                # Only add if we haven't seen this segment before
                if segment_key not in added_segments:
                    wall_segment = {
                        'id': f'wall_room_{len(wall_segments)}',
                        'start': list(start),
                        'end': list(end),
                        'length': length,
                        'color': [245, 245, 220, 255]
                    }
                    wall_segments.append(wall_segment)
                    added_segments[segment_key] = True
        
        # Add these segments to our walls
        self.walls = wall_segments
        return wall_segments
    
    def _round_point(self, point, tolerance=1):
        """Round a point to reduce duplicate walls that are very close"""
        return (round(point[0] / tolerance) * tolerance, 
                round(point[1] / tolerance) * tolerance)
    
    def _create_segment_key(self, p1, p2):
        """Create a unique key for a wall segment, regardless of direction"""
        # Sort points to ensure (x1,y1)-(x2,y2) and (x2,y2)-(x1,y1) get the same key
        if p1 < p2:
            return f"{p1[0]}_{p1[1]}_{p2[0]}_{p2[1]}"
        else:
            return f"{p2[0]}_{p2[1]}_{p1[0]}_{p1[1]}"
    
    def detect_missing_interior_walls(self):
        """Detect interior walls that might be missing between room contours"""
        # This is a simple method to detect potential interior walls
        # by looking for nearby but not touching room contour points
        potential_walls = []
        
        # Get all corners from all rooms
        room_corners = []
        for room in self.rooms:
            for pt in room['contour']:
                room_corners.append(tuple(pt))
        
        # Calculate the distance threshold based on the average wall thickness
        threshold = 20  # Distance in pixels to consider as potential wall connection
        
        # Check each corner against all others
        for i, corner1 in enumerate(room_corners):
            for corner2 in room_corners[i+1:]:
                # Calculate distance
                dist = np.sqrt((corner1[0]-corner2[0])**2 + (corner1[1]-corner2[1])**2)
                
                # If within threshold, check if a wall already exists between these points
                if dist > 5 and dist < threshold:  # Not too close, not too far
                    # Check if there's already a wall between these corners (or very close)
                    wall_exists = False
                    for wall in self.walls:
                        # Calculate distances from wall endpoints to both corners
                        dist1_start = np.sqrt((wall['start'][0]-corner1[0])**2 + (wall['start'][1]-corner1[1])**2)
                        dist1_end = np.sqrt((wall['end'][0]-corner1[0])**2 + (wall['end'][1]-corner1[1])**2)
                        dist2_start = np.sqrt((wall['start'][0]-corner2[0])**2 + (wall['start'][1]-corner2[1])**2)
                        dist2_end = np.sqrt((wall['end'][0]-corner2[0])**2 + (wall['end'][1]-corner2[1])**2)
                        
                        # If wall connects these corners (within tolerance)
                        if (dist1_start < 5 and dist2_end < 5) or (dist1_end < 5 and dist2_start < 5):
                            wall_exists = True
                            break
                    
                    # If no wall exists and the corners aren't already connected, add a potential wall
                    if not wall_exists:
                        # Create a unique key to avoid duplicates
                        segment_key = self._create_segment_key(
                            self._round_point(corner1, tolerance=5),
                            self._round_point(corner2, tolerance=5)
                        )
                        
                        # Check if this wall would make sense (not crossing through rooms)
                        midpoint = ((corner1[0] + corner2[0]) / 2, (corner1[1] + corner2[1]) / 2)
                        is_valid = self._check_wall_validity(corner1, corner2, midpoint)
                        
                        if is_valid:
                            new_wall = {
                                'id': f'wall_interior_{len(potential_walls)}',
                                'start': list(corner1),
                                'end': list(corner2),
                                'length': dist,
                                'color': [245, 245, 220, 255]  # Different color for interior walls
                            }
                            potential_walls.append(new_wall)
        
        # Filter out walls that are too close to existing walls
        filtered_walls = self._filter_duplicate_walls(potential_walls)
        
        # Add the filtered walls to our walls
        self.walls.extend(filtered_walls)
        return filtered_walls
        
    def _check_wall_validity(self, p1, p2, midpoint):
        """Check if a potential wall is valid (not crossing through rooms)"""
        # This is a simplified check - a more complex approach would use ray casting
        # For now, we'll just check that the midpoint is not inside any room
        for room in self.rooms:
            contour = np.array(room['contour'])
            if cv2.pointPolygonTest(contour, midpoint, False) > 0:
                # Midpoint is inside a room, wall is invalid
                return False
        return True
    
    def _filter_duplicate_walls(self, walls):
        """Filter out walls that are too similar to existing ones"""
        filtered = []
        existing_keys = {self._create_segment_key(self._round_point(tuple(w['start'])), 
                                                 self._round_point(tuple(w['end']))): True 
                        for w in self.walls}
        
        for wall in walls:
            key = self._create_segment_key(self._round_point(tuple(wall['start'])), 
                                         self._round_point(tuple(wall['end'])))
            if key not in existing_keys:
                filtered.append(wall)
                existing_keys[key] = True
                
        return filtered

    def triangulate_polygon(self, vertices_2d):
        vertices_np = np.array(vertices_2d)
        if len(vertices_np) < 3:
            return []
        try:
            triangles = trimesh.triangulate.earcut(vertices_np.flatten(), dim=2)
            return np.array(triangles).reshape(-1, 3)
        except:
            return [[0, i, i + 1] for i in range(1, len(vertices_2d) - 1)]

    def create_3d_model(self, scale_factor=0.02):
        scene = trimesh.Scene()

        # Create the floor
        floor_vertices = [
            [0, 0, 0],
            [self.width * scale_factor, 0, 0],
            [self.width * scale_factor, self.height * scale_factor, 0],
            [0, self.height * scale_factor, 0]
        ]
        floor_faces = [[0, 1, 2], [0, 2, 3]]
        floor_mesh = trimesh.Trimesh(vertices=floor_vertices, faces=floor_faces)
        floor_mesh.visual.face_colors = [200, 200, 200, 255]
        scene.add_geometry(floor_mesh, node_name='floor')

        # Add room floors
        for room in self.rooms:
            contour = np.array(room['contour'])
            vertices = [[pt[0] * scale_factor, pt[1] * scale_factor, self.floor_thickness] for pt in contour]
            vertices_2d = [(v[0], v[1]) for v in vertices]  # Project to XY plane for triangulation
            triangles = self.triangulate_polygon(vertices_2d)
            if triangles and len(triangles) > 0:
                room_mesh = trimesh.Trimesh(vertices=vertices, faces=triangles)
                room_mesh.visual.face_colors = room['color'] + [255]
                scene.add_geometry(room_mesh, node_name=room['id'])

        # Create 3D walls with proper positioning
        for i, wall in enumerate(self.walls):
            # Extract wall endpoints and convert to 3D coordinates
            start_3d = [wall['start'][0] * scale_factor, wall['start'][1] * scale_factor, 0]
            end_3d = [wall['end'][0] * scale_factor, wall['end'][1] * scale_factor, 0]
            
            # Calculate wall direction and length in XY plane
            direction = np.array([end_3d[0] - start_3d[0], end_3d[1] - start_3d[1], 0])
            length = np.linalg.norm(direction[:2])  # Length in XY plane
            
            if length < 1e-6:  # Skip very short walls
                continue
            
            # Calculate the midpoint of the wall line
            midpoint = [(start_3d[0] + end_3d[0])/2, (start_3d[1] + end_3d[1])/2, self.wall_height/2]
            
            # Calculate normal vector to wall direction (perpendicular)
            norm_direction = direction / length
            normal = np.array([-norm_direction[1], norm_direction[0], 0])
            
            # Position wall directly on the boundary line
            midpoint_offset = midpoint
            
            # Create a wall box with proper dimensions
            wall_box = trimesh.creation.box(
                extents=[length, self.wall_thickness, self.wall_height]
            )
            
            # Calculate rotation angle in XY plane
            angle = np.arctan2(direction[1], direction[0])
            
            # Create rotation matrix for Z-axis rotation (to align with wall direction)
            rotation = trimesh.transformations.rotation_matrix(angle, [0, 0, 1])
            
            # Apply rotation around Z-axis
            wall_box.apply_transform(rotation)
            
            # Create translation matrix to position the wall
            translation = trimesh.transformations.translation_matrix(midpoint_offset)
            
            # Apply translation
            wall_box.apply_transform(translation)
            
            # Set wall color to beige
            wall_box.visual.face_colors = [245, 245, 220, 255]  # Beige
            
            # Add to scene
            scene.add_geometry(wall_box, node_name=f'wall_{i}')

        return scene

    def visualize(self, scene):
        scene.show()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Convert 2D floorplan to basic 3D model (rooms + walls).")
    parser.add_argument("--input", type=str, default="1.png", help="Path to the floorplan image")
    parser.add_argument("--scale", type=float, default=0.02, help="Scale factor from pixels to meters")
    parser.add_argument("--no-view", action='store_true', help="Don't show the 3D model")

    args = parser.parse_args()

    if not os.path.exists(args.input):
        print(f"Error: input image '{args.input}' not found.")
        exit(1)  # Use exit() instead of return

    converter = FloorPlanTo3D()
    converter.load_image(args.input)
    converter.detect_rooms()
    
    # Extract walls directly from room contours
    converter.extract_walls_from_rooms()
    
    # Optionally detect any missing interior walls
    converter.detect_missing_interior_walls()
    
    scene = converter.create_3d_model(scale_factor=args.scale)

    if not args.no_view:
        converter.visualize(scene)