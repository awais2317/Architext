# # import tkinter as tk
# # import math
# # from tkinter import Button, Text, Frame, Label
# # from PIL import Image, ImageDraw, ImageTk
# # from predict import predict_prepare
# # from functools import partial
# # from prompt2json import prompt2json, updatePrompt
# # from openai import OpenAI
# # import json
#
# # api_info=json.load(open("api_info.json"))
#
# # client = OpenAI(
# #     # 此处请替换自己的api
# #     api_key=api_info["api_key"],
# #     base_url=api_info["base_url"],
# # )
#
#
# # class DrawingApp:
# #     def __init__(self, root):
#
# #         self.root = root
# #         self.root.title("Floor Plan Generator")
#
# #         top_frame = Frame(root)
# #         top_frame.pack(side=tk.TOP, fill=tk.X)
#
# #         pil_image = Image.open("label.png")
# #         resized_image = pil_image.resize((400, 100), Image.Resampling.LANCZOS)
# #         self.label_image = ImageTk.PhotoImage(resized_image)
# #         label = Label(top_frame, image=self.label_image)
# #         label.pack(side=tk.BOTTOM)
#
# #         bottom_frame = Frame(root)
# #         bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5, padx=5)
#
# #         self.canvas = tk.Canvas(root, bg="white", width=400, height=400)
# #         self.canvas.pack(expand=tk.YES, fill=tk.BOTH)
#
# #         self.draw_mode_button = Button(
# #             top_frame, text="Line", command=self.toggle_draw_mode
# #         )
# #         self.draw_mode_button.pack(side=tk.LEFT, padx=5)
#
# #         undo_button = Button(top_frame, text="Cancel (ctrl-z)", command=self.undo)
# #         undo_button.pack(side=tk.LEFT, pady=5, padx=5)
#
# #         clear_button = Button(top_frame, text="Clear", command=self.clear_canvas)
# #         clear_button.pack(side=tk.RIGHT, pady=5, padx=5)
#
# #         self.generate_button = Button(
# #             top_frame,
# #             text="Generate",
# #             command=partial(self.generate_image, repredict=False),
# #         )
# #         self.generate_button.pack(side=tk.RIGHT, pady=5, padx=5)
#
# #         self.regenerate_button = Button(
# #             top_frame,
# #             text="Regenerate",
# #             command=partial(self.generate_image, repredict=True),
# #         )
# #         self.regenerate_button.pack(side=tk.RIGHT, pady=5, padx=5)
# #         self.regenerate_button.config(state=tk.DISABLED)
#
# #         self.save_button = Button(top_frame, text="Save", command=self.save_image)
# #         self.save_button.pack(side=tk.RIGHT, pady=5, padx=5)
# #         self.save_button.config(state=tk.DISABLED)
#
# #         self.text_input = Label(bottom_frame, text="Text prompt")
# #         self.text_input.pack(side=tk.LEFT, padx=5)
#
# #         self.text_input = Text(bottom_frame, width=45, height=4)
# #         self.text_input.place
# #         self.text_input.pack(side=tk.RIGHT, padx=5)
#
# #         self.drawing_enabled = False
# #         self.last_point = None
# #         self.lines = []
# #         self.image = Image.new("RGB", (400, 400), "white")
# #         self.image_draw = ImageDraw.Draw(self.image)
#
# #         self.canvas.bind("<Button-1>", self.handle_click)
# #         self.canvas.bind("<Motion>", self.on_mouse_move)
# #         self.root.bind("<Control-z>", self.undo)
# #         self.root.bind("<Escape>", self.exit_draw_mode)
#
# #         self.text_history = []
# #         self.binary_image = None
#
# #         self.trainer=predict_prepare()
#
# #     def toggle_draw_mode(self):
# #         self.drawing_enabled = not self.drawing_enabled
# #         self.draw_mode_button.config(
# #             text="Exit (Esc)" if self.drawing_enabled else "Line"
# #         )
# #         if not self.drawing_enabled:
# #             self.canvas.delete("temp_line")
# #             self.last_point = None
#
# #     def handle_click(self, event):
# #         if not self.drawing_enabled:
# #             return
#
# #         snap_point = self.get_snap_point(event.x, event.y)
# #         if self.last_point:
# #             self.canvas.create_line(self.last_point + snap_point, fill="black", width=2)
# #             self.image_draw.line(self.last_point + snap_point, fill="black", width=2)
# #             self.lines.append((self.last_point, snap_point))
# #         self.last_point = snap_point
# #         self.canvas.delete("temp_line")
#
# #     def on_mouse_move(self, event):
# #         if not self.drawing_enabled or not self.last_point:
# #             return
# #         snap_point = self.get_snap_point(event.x, event.y)
# #         self.canvas.delete("temp_line")
# #         self.canvas.create_line(
# #             self.last_point + snap_point, fill="black", dash=(4, 2), tags="temp_line"
# #         )
#
# #     def get_snap_point(self, x, y):
# #         # Calculate the angle for orthogonal snapping
# #         if self.last_point:
# #             dx, dy = x - self.last_point[0], y - self.last_point[1]
# #             if dx != 0:  # Prevent division by zero
# #                 angle = abs(
# #                     math.atan(dy / dx) * (180 / math.pi)
# #                 )  # Convert angle to degrees
# #                 # Check if the angle is within 10 degrees of horizontal or vertical
# #                 if angle < 10 or angle > 80:
# #                     if abs(dx) > abs(dy):
# #                         for line in self.lines[:-1]:
# #                             if abs(x - line[0][0]) < 10:
# #                                 return (line[0][0], self.last_point[1])
# #                         return (x, self.last_point[1])  # Snap horizontally
# #                     else:
# #                         for line in self.lines[:-1]:
# #                             if abs(y - line[0][1]) < 10:
# #                                 return (self.last_point[0], line[0][1])
# #                         return (self.last_point[0], y)  # Snap vertically
# #         # Endpoint snapping
# #         for line in self.lines[:-1]:
# #             for point in (line[0], line[1]):
# #                 if abs(x - point[0]) < 10 and abs(y - point[1]) < 10:
# #                     return point
# #                 if abs(x - point[0]) < 10:
# #                     return (point[0], y)
# #                 if abs(y - point[1]) < 10:
# #                     return (x, point[1])
# #         return (x, y)
#
# #     def undo(self, event=None):
# #         if not self.lines:
# #             return
# #         self.lines.pop()
# #         self.last_point = self.lines[-1][1] if self.lines else None
# #         self.redraw_canvas()
#
# #     def redraw_canvas(self):
# #         self.canvas.delete("all")
# #         self.image = Image.new("RGB", (400, 400), "white")
# #         self.image_draw = ImageDraw.Draw(self.image)
# #         for line in self.lines:
# #             self.canvas.create_line(line[0] + line[1], fill="black", width=2)
# #             self.image_draw.line(line[0] + line[1], fill="black", width=2)
#
# #     def get_binary(self):
# #         if len(self.lines) > 1:
# #             self.image_draw.line(
# #                 self.lines[-1][1] + self.lines[0][0], fill="black", width=2
# #             )
#
# #         fill_image = self.image.copy()
# #         fill_draw = ImageDraw.Draw(fill_image)
#
# #         for line in self.lines:
# #             fill_draw.line(line[0] + line[1], fill="black", width=2)
#
# #         bbox = fill_image.getbbox()
# #         ImageDraw.floodfill(
# #             fill_image, xy=(bbox[0] + 1, bbox[1] + 1), value=(0, 0, 0), border=None
# #         )
#
# #         gray_image = fill_image.convert("L")
# #         binary_image = gray_image.point(lambda x: 0 if x > 128 else 255, "1")
#
# #         binary_image = binary_image.resize((64, 64), Image.Resampling.BOX)
# #         self.binary_image = binary_image
#
# #     def exit_draw_mode(self, event=None):
# #         self.drawing_enabled = False
# #         self.draw_mode_button.config(text="Line")
# #         self.canvas.delete("temp_line")  # Remove any temporary line
# #         self.last_point = None  # Reset last point
#
# #     def clear_canvas(self):
# #         self.canvas.delete("all")
# #         self.lines = []
# #         self.image = Image.new("RGB", (400, 400), "white")
# #         self.image_draw = ImageDraw.Draw(self.image)
# #         self.text_input.delete(1.0, tk.END)
# #         self.exit_draw_mode()
# #         self.binary_image = None
# #         self.generate_button.config(text="Generate")
# #         self.regenerate_button.config(state=tk.DISABLED)
# #         self.save_button.config(state=tk.DISABLED)
#
# #     def generate_image(self, repredict=False):
# #         text = self.text_input.get("1.0", tk.END)
# #         if self.binary_image is None:
# #             self.get_binary()
# #         mask = self.binary_image
# #         # save mask
# #         mask.save("mask.png")
#
# #         ## text generation ###########
# #         if len(text) < 5:
# #             new_text = self.text_history[-1]
# #         if repredict:
# #             self.text_history = []
# #             if len(text) >= 5:
# #                 new_text, mid = prompt2json(text, client=client, model=api_info["model"])
# #         else:
# #             if self.generate_button.cget("text") == "Generate":
# #                 new_text, mid = prompt2json(text, client=client, model=api_info["model"])
# #             elif self.generate_button.cget("text") == "Edit":
# #                 new_text, mid = updatePrompt(
# #                     original_json_str=self.mid,
# #                     new_description=text,
# #                     client=client,
# #                     model=api_info["model"],
# #                 )
# #             self.mid=mid
# #         # save new_text as json
# #         with open("new_text.json", "w") as f:
# #             f.write(new_text)
# #         self.text_history.append(new_text)
# #         ##############################
#
# #         prediction = self.trainer.predict(mask, new_text, repredict=repredict)
# #         self.canvas.delete("all")
# #         self.lines = []
# #         self.text_input.delete(1.0, tk.END)
# #         # draw prediction on canvas
# #         prediction = prediction.resize((400, 400))
# #         self.image = prediction
# #         self.image_draw = ImageDraw.Draw(self.image)
# #         self.tk_image = ImageTk.PhotoImage(prediction)
# #         self.canvas.create_image(0, 0, image=self.tk_image, anchor=tk.NW)
# #         self.exit_draw_mode()
# #         self.generate_button.config(text="Edit")
# #         self.regenerate_button.config(state=tk.NORMAL)
# #         self.save_button.config(state=tk.NORMAL)
#
# #     def save_image(self):
# #         self.image.save("drawing.png")
#
#
# # root = tk.Tk()
# # app = DrawingApp(root)
# # root.mainloop()
#
#
# import tkinter as tk
# import math
# from tkinter import Button, Text, Frame, Label, filedialog
# from PIL import Image, ImageDraw, ImageTk
# from predict import predict_prepare
# from functools import partial
# from prompt2json import prompt2json, updatePrompt
# from openai import OpenAI
# import json
# import os
# import numpy as np
# import trimesh
# import cv2
# from floorplan_to_3d_conversion import FloorPlanTo3D
#
# api_info = json.load(open("api_info.json"))
#
# client = OpenAI(
#     api_key=api_info["api_key"],
#     base_url=api_info["base_url"],
# )
#
#
# class DrawingApp:
#     def __init__(self, root):
#         self.root = root
#         self.root.title("Floor Plan Generator")
#
#         top_frame = Frame(root)
#         top_frame.pack(side=tk.TOP, fill=tk.X)
#
#         pil_image = Image.open("label.png")
#         resized_image = pil_image.resize((400, 100), Image.Resampling.LANCZOS)
#         self.label_image = ImageTk.PhotoImage(resized_image)
#         label = Label(top_frame, image=self.label_image)
#         label.pack(side=tk.BOTTOM)
#
#         bottom_frame = Frame(root)
#         bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5, padx=5)
#
#         self.canvas = tk.Canvas(root, bg="white", width=400, height=400)
#         self.canvas.pack(expand=tk.YES, fill=tk.BOTH)
#
#         self.draw_mode_button = Button(
#             top_frame, text="Line", command=self.toggle_draw_mode
#         )
#         self.draw_mode_button.pack(side=tk.LEFT, padx=5)
#
#         undo_button = Button(top_frame, text="Cancel (ctrl-z)", command=self.undo)
#         undo_button.pack(side=tk.LEFT, pady=5, padx=5)
#
#         clear_button = Button(top_frame, text="Clear", command=self.clear_canvas)
#         clear_button.pack(side=tk.LEFT, pady=5, padx=5)
#
#         self.generate_button = Button(
#             top_frame,
#             text="Generate",
#             command=partial(self.generate_image, repredict=False),
#         )
#         self.generate_button.pack(side=tk.LEFT, pady=5, padx=5)
#
#         self.regenerate_button = Button(
#             top_frame,
#             text="Regenerate",
#             command=partial(self.generate_image, repredict=True),
#         )
#         self.regenerate_button.pack(side=tk.LEFT, pady=5, padx=5)
#         self.regenerate_button.config(state=tk.DISABLED)
#
#         self.save_button = Button(top_frame, text="Save", command=self.save_image)
#         self.save_button.pack(side=tk.LEFT, pady=5, padx=5)
#         self.save_button.config(state=tk.DISABLED)
#
#         # Add 3D conversion button
#         self.convert_3d_button = Button(
#             top_frame,
#             text="Convert to 3D",
#             command=self.convert_to_3d
#         )
#         self.convert_3d_button.pack(side=tk.LEFT, pady=5, padx=5)
#         self.convert_3d_button.config(state=tk.DISABLED)
#
#         # Add Save OBJ button
#         self.save_obj_button = Button(
#             top_frame,
#             text="Save OBJ",
#             command=self.save_obj
#         )
#         self.save_obj_button.pack(side=tk.LEFT, pady=5, padx=5)
#         self.save_obj_button.config(state=tk.DISABLED)
#
#         self.text_input = Label(bottom_frame, text="Text prompt")
#         self.text_input.pack(side=tk.LEFT, padx=5)
#
#         self.text_input = Text(bottom_frame, width=45, height=4)
#         self.text_input.place
#         self.text_input.pack(side=tk.RIGHT, padx=5)
#
#         self.drawing_enabled = False
#         self.last_point = None
#         self.lines = []
#         self.image = Image.new("RGB", (400, 400), "white")
#         self.image_draw = ImageDraw.Draw(self.image)
#
#         # Add 3D model attributes
#         self.scene = None
#         self.converter = FloorPlanTo3D()
#
#         self.canvas.bind("<Button-1>", self.handle_click)
#         self.canvas.bind("<Motion>", self.on_mouse_move)
#         self.root.bind("<Control-z>", self.undo)
#         self.root.bind("<Escape>", self.exit_draw_mode)
#
#         self.text_history = []
#         self.binary_image = None
#
#         self.trainer = predict_prepare()
#
#     def toggle_draw_mode(self):
#         self.drawing_enabled = not self.drawing_enabled
#         self.draw_mode_button.config(
#             text="Exit (Esc)" if self.drawing_enabled else "Line"
#         )
#         if not self.drawing_enabled:
#             self.canvas.delete("temp_line")
#             self.last_point = None
#
#     def handle_click(self, event):
#         if not self.drawing_enabled:
#             return
#
#         snap_point = self.get_snap_point(event.x, event.y)
#         if self.last_point:
#             self.canvas.create_line(self.last_point + snap_point, fill="black", width=2)
#             self.image_draw.line(self.last_point + snap_point, fill="black", width=2)
#             self.lines.append((self.last_point, snap_point))
#         self.last_point = snap_point
#         self.canvas.delete("temp_line")
#
#     def on_mouse_move(self, event):
#         if not self.drawing_enabled or not self.last_point:
#             return
#         snap_point = self.get_snap_point(event.x, event.y)
#         self.canvas.delete("temp_line")
#         self.canvas.create_line(
#             self.last_point + snap_point, fill="black", dash=(4, 2), tags="temp_line"
#         )
#
#     def get_snap_point(self, x, y):
#         # Calculate the angle for orthogonal snapping
#         if self.last_point:
#             dx, dy = x - self.last_point[0], y - self.last_point[1]
#             if dx != 0:  # Prevent division by zero
#                 angle = abs(
#                     math.atan(dy / dx) * (180 / math.pi)
#                 )  # Convert angle to degrees
#                 # Check if the angle is within 10 degrees of horizontal or vertical
#                 if angle < 10 or angle > 80:
#                     if abs(dx) > abs(dy):
#                         for line in self.lines[:-1]:
#                             if abs(x - line[0][0]) < 10:
#                                 return (line[0][0], self.last_point[1])
#                         return (x, self.last_point[1])  # Snap horizontally
#                     else:
#                         for line in self.lines[:-1]:
#                             if abs(y - line[0][1]) < 10:
#                                 return (self.last_point[0], line[0][1])
#                         return (self.last_point[0], y)  # Snap vertically
#         # Endpoint snapping
#         for line in self.lines[:-1]:
#             for point in (line[0], line[1]):
#                 if abs(x - point[0]) < 10 and abs(y - point[1]) < 10:
#                     return point
#                 if abs(x - point[0]) < 10:
#                     return (point[0], y)
#                 if abs(y - point[1]) < 10:
#                     return (x, point[1])
#         return (x, y)
#
#     def undo(self, event=None):
#         if not self.lines:
#             return
#         self.lines.pop()
#         self.last_point = self.lines[-1][1] if self.lines else None
#         self.redraw_canvas()
#
#     def redraw_canvas(self):
#         self.canvas.delete("all")
#         self.image = Image.new("RGB", (400, 400), "white")
#         self.image_draw = ImageDraw.Draw(self.image)
#         for line in self.lines:
#             self.canvas.create_line(line[0] + line[1], fill="black", width=2)
#             self.image_draw.line(line[0] + line[1], fill="black", width=2)
#
#     def get_binary(self):
#         if len(self.lines) > 1:
#             self.image_draw.line(
#                 self.lines[-1][1] + self.lines[0][0], fill="black", width=2
#             )
#
#         fill_image = self.image.copy()
#         fill_draw = ImageDraw.Draw(fill_image)
#
#         for line in self.lines:
#             fill_draw.line(line[0] + line[1], fill="black", width=2)
#
#         bbox = fill_image.getbbox()
#         ImageDraw.floodfill(
#             fill_image, xy=(bbox[0] + 1, bbox[1] + 1), value=(0, 0, 0), border=None
#         )
#
#         gray_image = fill_image.convert("L")
#         binary_image = gray_image.point(lambda x: 0 if x > 128 else 255, "1")
#
#         binary_image = binary_image.resize((64, 64), Image.Resampling.BOX)
#         self.binary_image = binary_image
#
#     def exit_draw_mode(self, event=None):
#         self.drawing_enabled = False
#         self.draw_mode_button.config(text="Line")
#         self.canvas.delete("temp_line")  # Remove any temporary line
#         self.last_point = None  # Reset last point
#
#     def clear_canvas(self):
#         self.canvas.delete("all")
#         self.lines = []
#         self.image = Image.new("RGB", (400, 400), "white")
#         self.image_draw = ImageDraw.Draw(self.image)
#         self.text_input.delete(1.0, tk.END)
#         self.exit_draw_mode()
#         self.binary_image = None
#         self.generate_button.config(text="Generate")
#         self.regenerate_button.config(state=tk.DISABLED)
#         self.save_button.config(state=tk.DISABLED)
#         self.convert_3d_button.config(state=tk.DISABLED)
#         self.save_obj_button.config(state=tk.DISABLED)
#         self.scene = None
#
#     def generate_image(self, repredict=False):
#         text = self.text_input.get("1.0", tk.END)
#         if self.binary_image is None:
#             self.get_binary()
#         mask = self.binary_image
#         # save mask
#         mask.save("mask.png")
#
#         ## text generation ###########
#         if len(text) < 5:
#             new_text = self.text_history[-1]
#         if repredict:
#             self.text_history = []
#             if len(text) >= 5:
#                 new_text, mid = prompt2json(text, client=client, model=api_info["model"])
#         else:
#             if self.generate_button.cget("text") == "Generate":
#                 new_text, mid = prompt2json(text, client=client, model=api_info["model"])
#             elif self.generate_button.cget("text") == "Edit":
#                 new_text, mid = updatePrompt(
#                     original_json_str=self.mid,
#                     new_description=text,
#                     client=client,
#                     model=api_info["model"],
#                 )
#             self.mid = mid
#         # save new_text as json
#         with open("new_text.json", "w") as f:
#             f.write(new_text)
#         self.text_history.append(new_text)
#         ##############################
#
#         prediction = self.trainer.predict(mask, new_text, repredict=repredict)
#         self.canvas.delete("all")
#         self.lines = []
#         self.text_input.delete(1.0, tk.END)
#         # draw prediction on canvas
#         prediction = prediction.resize((400, 400))
#         self.image = prediction
#         self.image_draw = ImageDraw.Draw(self.image)
#         self.tk_image = ImageTk.PhotoImage(prediction)
#         self.canvas.create_image(0, 0, image=self.tk_image, anchor=tk.NW)
#         self.exit_draw_mode()
#         self.generate_button.config(text="Edit")
#         self.regenerate_button.config(state=tk.NORMAL)
#         self.save_button.config(state=tk.NORMAL)
#         self.convert_3d_button.config(state=tk.NORMAL)
#
#     def save_image(self):
#         file_path = filedialog.asksaveasfilename(
#             defaultextension=".png",
#             filetypes=[("PNG Files", "*.png"), ("All Files", "*.*")]
#         )
#         if file_path:
#             self.image.save(file_path)
#
#     def convert_to_3d(self):
#         # Save the current image temporarily
#         temp_file = "temp_floorplan.png"
#         self.image.save(temp_file)
#
#         # Process with the 3D converter
#         self.converter.load_image(temp_file)
#         self.converter.detect_rooms()
#         self.converter.extract_walls_from_rooms()
#         self.converter.detect_missing_interior_walls()
#
#         # Create the 3D model
#         self.scene = self.converter.create_3d_model(scale_factor=0.02)
#
#         # Show the 3D model
#         self.converter.visualize(self.scene)
#
#         # Enable save OBJ button
#         self.save_obj_button.config(state=tk.NORMAL)
#
#         # Clean up temp file
#         try:
#             os.remove(temp_file)
#         except:
#             pass
#
#     def save_obj(self):
#         if self.scene is None:
#             return
#
#         file_path = filedialog.asksaveasfilename(
#             defaultextension=".obj",
#             filetypes=[("OBJ Files", "*.obj"), ("All Files", "*.*")]
#         )
#
#         if file_path:
#             # Export the scene as OBJ
#             self.scene.export(file_path)
#
#
# if __name__ == "__main__":
#     root = tk.Tk()
#     app = DrawingApp(root)
#     root.mainloop()


from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image, ImageDraw
import io
import os
import uuid
from typing import Optional
import shutil
import json
from predict import predict_prepare
from prompt2json import prompt2json, updatePrompt
from openai import OpenAI
from floorplan_to_3d_conversion import FloorPlanTo3D

app = FastAPI(title="Floor Plan Generator API")

# Load API information
api_info = json.load(open("api_info.json"))

# Initialize OpenAI client
client = OpenAI(
    api_key=api_info["api_key"],
    base_url=api_info["base_url"],
)

# Initialize the predictor
trainer = predict_prepare()

# Initialize 3D converter
converter = FloorPlanTo3D()

# Create temporary directories if they don't exist
os.makedirs("temp_uploads", exist_ok=True)
os.makedirs("temp_results", exist_ok=True)


@app.get("/")
async def root():
    return {"message": "Floor Plan Generator API"}


@app.post("/generate-floor-plan/")
async def generate_floor_plan(
        mask: UploadFile = File(...),
        text_prompt: str = Form(...),
        repredict: bool = Form(False),
        previous_mid: Optional[str] = Form(None)
):
    # Generate a unique ID for this request
    request_id = str(uuid.uuid4())

    # Save the uploaded mask temporarily
    mask_path = f"temp_uploads/{request_id}_mask.png"
    with open(mask_path, "wb") as buffer:
        shutil.copyfileobj(mask.file, buffer)

    try:
        # Process the mask
        mask_image = Image.open(mask_path).convert("L")
        # Convert to binary and resize
        binary_image = mask_image.point(lambda x: 0 if x > 128 else 255, "1")
        binary_image = binary_image.resize((64, 64), Image.Resampling.BOX)

        # Save processed mask
        processed_mask_path = f"temp_uploads/{request_id}_processed_mask.png"
        binary_image.save(processed_mask_path)

        # Generate text JSON
        if repredict and previous_mid:
            new_text, mid = updatePrompt(
                original_json_str=previous_mid,
                new_description=text_prompt,
                client=client,
                model=api_info["model"]
            )
        else:
            new_text, mid = prompt2json(
                text_prompt,
                client=client,
                model=api_info["model"]
            )

        # Save new_text as JSON for debugging
        json_path = f"temp_results/{request_id}_prompt.json"
        with open(json_path, "w") as f:
            f.write(new_text)

        # Generate prediction
        prediction = trainer.predict(binary_image, new_text, repredict=repredict)

        # Save the resulting image
        result_path = f"temp_results/{request_id}_result.png"
        prediction.save(result_path)

        return {
            "request_id": request_id,
            "message": "Floor plan generated successfully",
            "mid": mid,  # Return the mid for potential future updates
            "result_url": f"/get-result/{request_id}"
        }

    except Exception as e:
        # Clean up files in case of error
        cleanup_files(request_id)
        raise HTTPException(status_code=500, detail=f"Error generating floor plan: {str(e)}")


@app.get("/get-result/{request_id}")
async def get_result(request_id: str):
    result_path = f"temp_results/{request_id}_result.png"
    if not os.path.exists(result_path):
        raise HTTPException(status_code=404, detail="Result not found")

    return FileResponse(result_path)


@app.post("/convert-to-3d/{request_id}")
async def convert_to_3d(request_id: str):
    result_path = f"temp_results/{request_id}_result.png"
    if not os.path.exists(result_path):
        raise HTTPException(status_code=404, detail="Floor plan not found")

    try:
        # Process with the 3D converter
        converter.load_image(result_path)
        converter.detect_rooms()
        converter.extract_walls_from_rooms()
        converter.detect_missing_interior_walls()

        # Create the 3D model
        scene = converter.create_3d_model(scale_factor=0.02)

        # Save the 3D model as OBJ
        obj_path = f"temp_results/{request_id}_model.obj"
        scene.export(obj_path)

        return {
            "request_id": request_id,
            "message": "3D model created successfully",
            "obj_url": f"/get-obj-model/{request_id}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error converting to 3D: {str(e)}")


@app.get("/get-obj-model/{request_id}")
async def get_obj_model(request_id: str):
    obj_path = f"temp_results/{request_id}_model.obj"
    if not os.path.exists(obj_path):
        raise HTTPException(status_code=404, detail="3D model not found")

    return FileResponse(obj_path, media_type="application/octet-stream", filename=f"{request_id}_model.obj")


@app.delete("/cleanup/{request_id}")
async def cleanup(request_id: str):
    cleanup_files(request_id)
    return {"message": "Files cleaned up successfully"}


def cleanup_files(request_id: str):
    """Remove temporary files associated with a request"""
    files_to_remove = [
        f"temp_uploads/{request_id}_mask.png",
        f"temp_uploads/{request_id}_processed_mask.png",
        f"temp_results/{request_id}_prompt.json",
        f"temp_results/{request_id}_result.png",
        f"temp_results/{request_id}_model.obj"
    ]

    for file_path in files_to_remove:
        if os.path.exists(file_path):
            os.remove(file_path)


if __name__ == "_main_":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)