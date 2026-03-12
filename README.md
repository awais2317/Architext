# 🏗️ Architext

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.0%2B-red.svg)](https://pytorch.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Architext** is an AI-powered architectural design system that transforms natural language descriptions into 3D floorplans using advanced diffusion models and graph neural networks.

## 🎥 Demo

> **[📹 Click here to watch the Architext Demo Video](https://github.com/awais2317/Architext/raw/main/Architext%20Demo.mp4)**

*See Architext in action - converting text prompts to architectural designs!*

### Demo Screenshots
<!-- Add screenshots here by dragging images into the repository -->
Coming soon...

## ✨ Features

- 🤖 **Natural Language Processing**: Convert text descriptions into structured architectural data
- 🎨 **Diffusion-Based Generation**: Advanced denoising diffusion models for high-quality floorplan generation
- 📐 **3D Conversion**: Transform 2D floorplans into 3D visualizations
- 🔄 **Cross-Attention Editing**: Fine-grained control over generated designs
- 📊 **Graph Neural Networks**: Leverage spatial relationships in architectural layouts
- 🖥️ **Interactive GUI**: User-friendly interface for design generation and editing

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- CUDA-compatible GPU (recommended)
- 8GB+ RAM

### Installation

1. Clone the repository:
```bash
git clone https://github.com/awais2317/Architext.git
cd Architext
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure your API key:
```bash
# Copy the example config file
cp config.example.json config.json

# Edit config.json and add your OpenAI API key
```

4. Run the application:
```bash
python GUI.py
```

Or start the API server:
```bash
python api_server.py
```

## 📁 Project Structure

```
Architext/
├── denoising_diffusion_pytorch/   # Core diffusion model implementation
│   ├── model.py                    # Main diffusion model
│   ├── trainer.py                  # Training logic
│   ├── graphormer.py              # Graph transformer architecture
│   └── ...
├── prompt2json/                    # Natural language processing
│   ├── extractInformation.py      # Information extraction
│   ├── jsonFormatting.py          # JSON structure formatting
│   └── prompt2Json.py             # Main conversion pipeline
├── GUI.py                          # Graphical user interface
├── api_server.py                   # REST API server
├── train.py                        # Model training script
├── predict.py                      # Inference script
├── floorplan_to_3d_conversion.py  # 3D conversion utilities
└── requirements.txt                # Python dependencies
```

## 🎯 Usage

### Text-to-Floorplan Generation

```python
from prompt2json import prompt2Json

# Convert natural language to structured format
description = "A 3-bedroom house with an open kitchen and living room"
json_output = prompt2Json.convert(description)

# Generate floorplan
# (Additional code for generation)
```

### Training Custom Models

```bash
python train.py --config config.json
```

### API Endpoints

The API server provides RESTful endpoints for:
- `/generate` - Generate floorplans from text
- `/convert` - Convert floorplans to 3D
- `/edit` - Edit existing designs

## 🛠️ Technologies

- **PyTorch**: Deep learning framework
- **Transformers**: T5 model for text understanding
- **DGL**: Deep Graph Library for graph neural networks
- **OpenCV**: Image processing
- **Trimesh**: 3D geometry processing
- **OpenAI API**: Enhanced natural language understanding

## 📊 Model Architecture

Architext combines multiple AI architectures:
1. **T5 Encoder**: Processes natural language descriptions
2. **Graphormer**: Encodes spatial relationships
3. **Denoising Diffusion**: Generates high-quality layouts
4. **Cross-Attention Mechanisms**: Enables precise editing and control

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Author

**Awais**
- GitHub: [@awais2317](https://github.com/awais2317)

## 🙏 Acknowledgments

- Built with the denoising-diffusion-pytorch library
- Inspired by advances in generative AI and architectural design

---

<div align="center">
Made with ❤️ for architects and designers
</div>
